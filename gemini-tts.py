# To run this code you need to install the following dependencies:
# pip install google-genai python-dotenv

import base64
import mimetypes
import os
import re
import struct
import argparse
import time
from typing import List, Tuple
from google import genai
from google.genai import types
from dotenv import load_dotenv


def save_binary_file(file_name, data):
    f = open(file_name, "wb")
    f.write(data)
    f.close()
    print(f"File saved to to: {file_name}")


def parse_srt_timestamp(timestamp: str) -> float:
    """Parse SRT timestamp format to seconds"""
    # Format: HH:MM:SS,mmm
    hours, minutes, seconds = timestamp.split(':')
    seconds, milliseconds = seconds.split(',')
    total_seconds = int(hours) * 3600 + int(minutes) * 60 + int(seconds) + int(milliseconds) / 1000
    return total_seconds


def format_srt_time(seconds: float) -> str:
    """Format seconds to SRT time format"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    milliseconds = int((seconds - int(seconds)) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"


def extract_srt_entries(srt_content: str) -> List[Tuple[float, float, str]]:
    """Extract timestamps and text from SRT content"""
    entries = []
    lines = srt_content.strip().split('\n')
    
    i = 0
    while i < len(lines):
        # Skip empty lines and sequence number lines
        if not lines[i].strip() or lines[i].isdigit():
            i += 1
            continue
            
        # Check if it's a timestamp line
        if '-->' in lines[i]:
            try:
                time_line = lines[i]
                start_time_str, end_time_str = time_line.split('-->')
                start_time = parse_srt_timestamp(start_time_str.strip())
                end_time = parse_srt_timestamp(end_time_str.strip())
                
                # Extract text content (may span multiple lines)
                i += 1
                text_lines = []
                while i < len(lines) and lines[i].strip() and not lines[i].isdigit():
                    text_lines.append(lines[i].strip())
                    i += 1
                
                text = ' '.join(text_lines)
                if text:  # Only add entry if text is not empty
                    entries.append((start_time, end_time, text))
                continue
            except Exception as e:
                print(f"Error parsing timestamp line: {lines[i]} - {e}")
        
        i += 1
    
    return entries


def generate_with_timing(srt_file_path: str, output_prefix: str = "output"):
    """Generate audio from SRT file while preserving timing information"""
    # Load environment variables from .env file
    load_dotenv()
    
    # Get API key from environment
    api_key = os.environ.get("GEMINI_API_KEY")
    
    # Check if API key is provided
    if not api_key:
        print("Error: GEMINI_API_KEY environment variable not set.")
        print("Please set your Gemini API key in a .env file or environment variable:")
        print("  Create a .env file with: GEMINI_API_KEY=your-api-key-here")
        return

    client = genai.Client(api_key=api_key)
    model = "gemini-2.5-pro-preview-tts"

    # Read SRT file
    with open(srt_file_path, 'r', encoding='utf-8') as f:
        srt_content = f.read()
    
    # Extract SRT entries
    entries = extract_srt_entries(srt_content)
    print(f"Extracted {len(entries)} SRT entries")
    
    # Process each entry
    for i, (start_time, end_time, text) in enumerate(entries):
        print(f"Processing entry {i+1}/{len(entries)}: {start_time}s-{end_time}s - {text[:50]}...")
        
        # Calculate duration for this segment
        duration = end_time - start_time
        
        # Create SRT chunk for this entry
        srt_chunk = f"{i+1}\n{format_srt_time(start_time)} --> {format_srt_time(end_time)}\n{text}"
        
        # Generate filename with timing information
        timestamp_filename = f"{output_prefix}_{i:04d}_{int(start_time*1000):08d}ms"
        
        # Configure generation
        contents = [
            types.Content(
                role="user",
                parts=[
                    types.Part.from_text(text=srt_chunk),
                ],
            ),
        ]
        
        generate_content_config = types.GenerateContentConfig(
            temperature=1,
            response_modalities=[
                "audio",
            ],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name="Zephyr"
                    )
                )
            ),
        )

        try:
            file_index = 0
            for chunk in client.models.generate_content_stream(
                model=model,
                contents=contents,
                config=generate_content_config,
            ):
                if (
                    chunk.candidates is None
                    or chunk.candidates[0].content is None
                    or chunk.candidates[0].content.parts is None
                ):
                    continue
                if chunk.candidates[0].content.parts[0].inline_data and chunk.candidates[0].content.parts[0].inline_data.data:
                    file_name = f"{timestamp_filename}_{file_index}"
                    file_index += 1
                    
                    inline_data = chunk.candidates[0].content.parts[0].inline_data
                    data_buffer = inline_data.data
                    file_extension = mimetypes.guess_extension(inline_data.mime_type)
                    if file_extension is None:
                        file_extension = ".wav"
                        data_buffer = convert_to_wav(inline_data.data, inline_data.mime_type)
                    save_binary_file(f"{file_name}{file_extension}", data_buffer)
                else:
                    print(chunk.text)
            
            # Add a small gap before next entry for editing purposes
            if i < len(entries) - 1:
                time.sleep(0.5)  # Half second gap between entries
                
        except Exception as e:
            print(f"Error processing entry {i+1}: {e}")
            continue


def convert_to_wav(audio_data: bytes, mime_type: str) -> bytes:
    """Generates a WAV file header for the given audio data and parameters.

    Args:
        audio_data: The raw audio data as a bytes object.
        mime_type: Mime type of the audio data.

    Returns:
        A bytes object representing the WAV file header.
    """
    parameters = parse_audio_mime_type(mime_type)
    bits_per_sample = parameters["bits_per_sample"]
    sample_rate = parameters["rate"]
    num_channels = 1
    data_size = len(audio_data)
    bytes_per_sample = bits_per_sample // 8
    block_align = num_channels * bytes_per_sample
    byte_rate = sample_rate * block_align
    chunk_size = 36 + data_size  # 36 bytes for header fields before data chunk size

    # http://soundfile.sapp.org/doc/WaveFormat/

    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",          # ChunkID
        chunk_size,       # ChunkSize (total file size - 8 bytes)
        b"WAVE",          # Format
        b"fmt ",          # Subchunk1ID
        16,               # Subchunk1Size (16 for PCM)
        1,                # AudioFormat (1 for PCM)
        num_channels,     # NumChannels
        sample_rate,      # SampleRate
        byte_rate,        # ByteRate
        block_align,      # BlockAlign
        bits_per_sample,  # BitsPerSample
        b"data",          # Subchunk2ID
        data_size         # Subchunk2Size (size of audio data)
    )
    return header + audio_data

def parse_audio_mime_type(mime_type: str) -> dict[str, int | None]:
    """Parses bits per sample and rate from an audio MIME type string.

    Assumes bits per sample is encoded like "L16" and rate as "rate=xxxxx".

    Args:
        mime_type: The audio MIME type string (e.g., "audio/L16;rate=24000").

    Returns:
        A dictionary with "bits_per_sample" and "rate" keys. Values will be
        integers if found, otherwise None.
    """
    bits_per_sample = 16
    rate = 24000

    # Extract rate from parameters
    parts = mime_type.split(";")
    for param in parts: # Skip the main type part
        param = param.strip()
        if param.lower().startswith("rate="):
            try:
                rate_str = param.split("=", 1)[1]
                rate = int(rate_str)
            except (ValueError, IndexError):
                # Handle cases like "rate=" with no value or non-integer value
                pass # Keep rate as default
        elif param.startswith("audio/L"):
            try:
                bits_per_sample = int(param.split("L", 1)[1])
            except (ValueError, IndexError):
                pass # Keep bits_per_sample as default if conversion fails

    return {"bits_per_sample": bits_per_sample, "rate": rate}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Generate TTS from SRT file with timing preservation')
    parser.add_argument('srt_file', help='Path to SRT file')
    parser.add_argument('--output', type=str, default='output', help='Output filename prefix')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.srt_file):
        print(f"Error: SRT file not found: {args.srt_file}")
        exit(1)
    
    generate_with_timing(args.srt_file, args.output)