#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re
import time
import argparse
from typing import List, Tuple


def parse_srt_timestamp(timestamp: str) -> float:
    """解析SRT时间戳格式为秒数"""
    # 格式: HH:MM:SS,mmm
    hours, minutes, seconds = timestamp.split(':')
    seconds, milliseconds = seconds.split(',')
    total_seconds = int(hours) * 3600 + int(minutes) * 60 + int(seconds) + int(milliseconds) / 1000
    return total_seconds


def format_srt_time(seconds: float) -> str:
    """将秒数格式化为SRT时间格式"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    milliseconds = int((seconds - int(seconds)) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{milliseconds:03d}"


def extract_srt_entries(srt_content: str) -> List[Tuple[float, float, str]]:
    """从SRT内容中提取时间戳和文本"""
    entries = []
    lines = srt_content.strip().split('\n')
    
    i = 0
    while i < len(lines):
        # 跳过空行和序号行
        if not lines[i].strip() or lines[i].isdigit():
            i += 1
            continue
            
        # 检查是否是时间戳行
        if '-->' in lines[i]:
            try:
                time_line = lines[i]
                start_time_str, end_time_str = time_line.split('-->')
                start_time = parse_srt_timestamp(start_time_str.strip())
                end_time = parse_srt_timestamp(end_time_str.strip())
                
                # 提取文本内容（可能跨越多行）
                i += 1
                text_lines = []
                while i < len(lines) and lines[i].strip() and not lines[i].isdigit():
                    text_lines.append(lines[i].strip())
                    i += 1
                
                text = ' '.join(text_lines)
                if text:  # 只有当文本不为空时才添加条目
                    entries.append((start_time, end_time, text))
                continue
            except Exception as e:
                print(f"Error parsing timestamp line: {lines[i]} - {e}")
        
        i += 1
    
    return entries


def analyze_srt_timing(srt_file_path: str):
    """分析SRT文件的时间戳间隔"""
    with open(srt_file_path, 'r', encoding='utf-8') as f:
        srt_content = f.read()
    
    entries = extract_srt_entries(srt_content)
    print(f"Total entries: {len(entries)}")
    
    if not entries:
        print("No valid entries found in SRT file")
        return
    
    # 分析时间间隔
    print("\nTiming Analysis:")
    print("=" * 50)
    
    total_duration = entries[-1][1] - entries[0][0]
    print(f"Total duration: {total_duration:.2f} seconds ({total_duration/60:.2f} minutes)")
    
    # 计算相邻条目之间的时间间隔
    gaps = []
    for i in range(1, len(entries)):
        prev_end = entries[i-1][1]
        curr_start = entries[i][0]
        gap = curr_start - prev_end
        gaps.append(gap)
    
    if gaps:
        avg_gap = sum(gaps) / len(gaps)
        max_gap = max(gaps)
        min_gap = min(gaps)
        print(f"Average gap between entries: {avg_gap:.3f} seconds")
        print(f"Maximum gap between entries: {max_gap:.3f} seconds")
        print(f"Minimum gap between entries: {min_gap:.3f} seconds")
    
    # 显示前几个条目的信息
    print("\nFirst 10 entries:")
    print("-" * 30)
    for i in range(min(10, len(entries))):
        start, end, text = entries[i]
        duration = end - start
        print(f"{i+1:3d}. {format_srt_time(start)} -> {format_srt_time(end)} ({duration:.3f}s) - {text[:50]}{'...' if len(text) > 50 else ''}")
    
    # 显示最后几个条目的信息
    if len(entries) > 10:
        print(f"\n... (skipping {len(entries) - 20} entries) ...\n")
        for i in range(max(10, len(entries)-10), len(entries)):
            start, end, text = entries[i]
            duration = end - start
            print(f"{i+1:3d}. {format_srt_time(start)} -> {format_srt_time(end)} ({duration:.3f}s) - {text[:50]}{'...' if len(text) > 50 else ''}")


def create_silence_files(srt_file_path: str, output_dir: str = "timing_files"):
    """为SRT文件创建静音文件占位符"""
    with open(srt_file_path, 'r', encoding='utf-8') as f:
        srt_content = f.read()
    
    entries = extract_srt_entries(srt_content)
    
    # 创建输出目录
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"Creating timing files in directory: {output_dir}")
    
    # 为每个条目创建文件
    for i, (start_time, end_time, text) in enumerate(entries):
        filename = f"{output_dir}/entry_{i:04d}_{int(start_time*1000):08d}ms.txt"
        duration = end_time - start_time
        
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(f"Entry {i+1}\n")
            f.write(f"Start time: {format_srt_time(start_time)} ({start_time:.3f}s)\n")
            f.write(f"End time: {format_srt_time(end_time)} ({end_time:.3f}s)\n")
            f.write(f"Duration: {duration:.3f} seconds\n")
            f.write(f"Text: {text}\n")
    
    print(f"Created {len(entries)} timing files")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Process SRT file timing information')
    parser.add_argument('srt_file', help='Path to SRT file')
    parser.add_argument('--output-dir', default='timing_files', help='Output directory for timing files')
    parser.add_argument('--analyze-only', action='store_true', help='Only analyze timing, do not create files')
    
    args = parser.parse_args()
    
    if not os.path.exists(args.srt_file):
        print(f"Error: SRT file not found: {args.srt_file}")
        exit(1)
    
    if args.analyze_only:
        analyze_srt_timing(args.srt_file)
    else:
        analyze_srt_timing(args.srt_file)
        create_silence_files(args.srt_file, args.output_dir)