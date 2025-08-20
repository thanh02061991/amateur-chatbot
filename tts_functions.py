import os
import re
import tempfile
import threading
import time
import pygame
from gtts import gTTS


def save_audio_file(text, output_folder="audio_files"):
    """
    Convert text to speech and save audio files to a folder
    
    Args:
        text (str): Text to convert to speech
        output_folder (str): Folder to save audio files
        
    Returns:
        list: List of saved audio file paths
    """
    try:
        # Create output folder if it doesn't exist
        if not os.path.exists(output_folder):
            os.makedirs(output_folder)
        
        # Split text by delimiters while keeping them
        delimiter_pattern = r"(?:[.?!:])"
        parts = re.split(delimiter_pattern, text)
        sentences = [p.strip() for p in parts]

        # Clean up the list: join delimiter with the previous sentence,
        # and remove empty strings and leading/trailing whitespace
        cleaned_sentences = []
        current_sentence = ""
        
        for part in parts:
            # Skip any empty strings resulting from the split
            if not part:
                continue
            
            # Check if the current part contains a URL pattern
            is_url_in_part = re.search(r"https?|www", part)
            
            # Check if the previous sentence part had a URL and is not yet a complete sentence
            is_continuing_url = current_sentence and re.search(r"https?|www", current_sentence)
            
            # If the current part is a URL or continues a URL, append it to the current sentence
            if is_url_in_part or is_continuing_url:
                # Append a space if the current sentence isn't empty
                if current_sentence:
                    current_sentence += " "
                current_sentence += part
            else:
                # If the current sentence has content and is not a URL, it's a complete sentence
                if current_sentence:
                    cleaned_sentences.append(current_sentence)
                # Start a new sentence
                current_sentence = part

        # Add the final sentence if it exists
        if current_sentence:
            cleaned_sentences.append(current_sentence)

        # Generate and save all TTS files
        saved_files = []
        for i, sentence in enumerate(cleaned_sentences):
            print("sentence =", sentence)
            # Create Google TTS object with Vietnamese
            tts = gTTS(text=sentence, lang='vi', slow=False)
            
            # Create unique file path in the output folder
            file_path = os.path.join(output_folder, f"tts_part_{i}.mp3")
            
            # Save TTS to file
            tts.save(file_path)
            saved_files.append(file_path)
            
        return saved_files
        
    except Exception as e:
        print(f"Error saving audio files: {str(e)}")
        return []


def play_audio_files(file_paths, cleanup_after_play=True):
    """
    Read and play audio files sequentially
    
    Args:
        file_paths (list): List of audio file paths to play
        cleanup_after_play (bool): Whether to delete files after playing
    """
    def play_files():
        try:
            # Initialize pygame mixer if not already done
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            
            for file_path in file_paths:
                if os.path.exists(file_path):
                    # Play using pygame
                    pygame.mixer.music.load(file_path)
                    pygame.mixer.music.play()
                    
                    # Wait for playback to finish
                    while pygame.mixer.music.get_busy():
                        time.sleep(0.1)
                    
                    # Stop and unload the music completely
                    pygame.mixer.music.stop()
                    pygame.mixer.music.unload()  # This releases the file handle
                    time.sleep(0.2)  # Give more time for the file to be released
                else:
                    print(f"Audio file not found: {file_path}")
            
            # Cleanup files if requested
            if cleanup_after_play:
                cleanup_audio_files(file_paths)
                
        except Exception as e:
            print(f"Error playing audio files: {str(e)}")
    
    # Run in separate thread
    play_thread = threading.Thread(target=play_files)
    play_thread.daemon = True
    play_thread.start()


def cleanup_audio_files(file_paths):
    """
    Clean up audio files with proper error handling
    
    Args:
        file_paths (list): List of file paths to delete
    """
    def delayed_cleanup():
        time.sleep(0.5)  # Wait for file to be fully released
        for file_path in file_paths:
            if file_path and os.path.exists(file_path):
                for attempt in range(5):  # More attempts
                    try:
                        os.unlink(file_path)
                        break
                    except OSError:
                        time.sleep(0.3)
                        if attempt == 4:  # Last attempt
                            # Don't log this as it's not critical
                            pass  # File will be cleaned up by system eventually
    
    # Run cleanup in a separate thread so it doesn't block
    cleanup_thread = threading.Thread(target=delayed_cleanup)
    cleanup_thread.daemon = True
    cleanup_thread.start()


def text_to_speech_combined(text, output_folder="audio_files", cleanup_after_play=True):
    """
    Combined function that saves audio files and plays them
    
    Args:
        text (str): Text to convert to speech
        output_folder (str): Folder to save audio files
        cleanup_after_play (bool): Whether to delete files after playing
    """
    # Save audio files
    saved_files = save_audio_file(text, output_folder)
    
    if saved_files:
        # Play audio files
        play_audio_files(saved_files, cleanup_after_play)
        return saved_files
    else:
        print("No audio files were created")
        return []


# Example usage:
if __name__ == "__main__":
    # Initialize pygame mixer
    pygame.mixer.init()
    
    sample_text = "Xin chào! Đây là một ví dụ về chuyển đổi văn bản thành giọng nói."
    
    # Method 1: Save and play separately
    audio_files = save_audio_file(sample_text, "my_audio_folder")
    if audio_files:
        play_audio_files(audio_files, cleanup_after_play=False)  # Keep files for later use
    
    # Method 2: Combined function
    # text_to_speech_combined(sample_text)