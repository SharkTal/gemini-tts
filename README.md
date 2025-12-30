# Gemini TTS Converter

This project is a tool to convert SRT (SubRip Subtitle) files into speech using Google's Gemini API. It generates individual audio files for each subtitle entry, preserving the timing information in the filenames to facilitate easy synchronization.

## Features

- **SRT Parsing**: robustly extracts text and timestamps from standard SRT files.
- **Gemini Integration**: utilizes the `gemini-2.5-pro-preview-tts` model for high-quality text-to-speech generation.
- **Timing Preservation**: output filenames include the entry index and start time (in milliseconds), making it easy to align audio with the original video or timeline.
- **Timing Analysis**: includes a utility script (`process_srt_timing.py`) to analyze subtitle duration and gaps, or to generate text-based metadata files for each entry.

## Prerequisites

- Python 3.8 or higher
- A Google Gemini API Key

## Installation

1.  Clone the repository:
    ```bash
    git clone <repository-url>
    cd gemini-tts
    ```

2.  Create and activate a virtual environment (optional but recommended):
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```

3.  Install the required dependencies:
    ```bash
    pip install -r requirements.txt
    ```

## Configuration

1.  Create a `.env` file in the project root directory.
2.  Add your Gemini API key to the `.env` file:
    ```env
    GEMINI_API_KEY=your_actual_api_key_here
    ```

## Usage

### 1. Generate Audio from SRT

To convert an SRT file to audio:

```bash
python gemini-tts.py path/to/your/file.srt
```

**Options:**
- `--output`: Specify a prefix for the output filenames (default: "output").

**Example:**
```bash
python gemini-tts.py my_subtitles.srt --output audio_clip
```
This will generate files like `audio_clip_0000_00001500ms_0.wav`.

### 2. Analyze SRT Timing

To view statistics about your subtitle file (duration, gaps between entries, etc.):

```bash
python process_srt_timing.py path/to/your/file.srt --analyze-only
```

### 3. Generate Timing Metadata

To generate text files containing metadata for each subtitle entry (useful for debugging or intermediate processing):

```bash
python process_srt_timing.py path/to/your/file.srt
```
This creates a `timing_files/` directory populated with text files for each entry.

## Project Structure

- `gemini-tts.py`: The main script for text-to-speech conversion.
- `process_srt_timing.py`: Utility script for timing analysis and metadata generation.
- `requirements.txt`: List of Python dependencies.

## License

[MIT](LICENSE)
