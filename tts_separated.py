import os
import re
import threading
import time
import pygame
from gtts import gTTS
import pyttsx3


def save_audio_file(text, output_folder="audio_files"):
    """Convert text to speech and save audio files to folder"""
    try:
        if not os.path.exists(output_folder):
            os.makedirs(output_folder)
        
        # Split text by delimiters
        parts = re.split(r"(?:[.?!:])", text)
        cleaned_sentences = []
        current_sentence = ""
        
        for part in parts:
            if not part:
                continue
            
            is_url_in_part = re.search(r"https?|www", part)
            is_continuing_url = current_sentence and re.search(r"https?|www", current_sentence)
            
            if is_url_in_part or is_continuing_url:
                if current_sentence:
                    current_sentence += " "
                current_sentence += part
            else:
                if current_sentence:
                    cleaned_sentences.append(current_sentence)
                current_sentence = part

        if current_sentence:
            cleaned_sentences.append(current_sentence)

        # Generate TTS files
        saved_files = []
        for i, sentence in enumerate(cleaned_sentences):
            tts = gTTS(text=sentence, lang='vi', slow=False)
            file_path = os.path.join(output_folder, f"tts_part_{i}.mp3")
            tts.save(file_path)
            saved_files.append(file_path)
            
        return saved_files
    except Exception as e:
        print(f"Google TTS error: {e}")
        return fallback_tts(text, output_folder)


def fallback_tts(text, output_folder="audio_files"):
    """Fallback TTS using pyttsx3"""
    def speak():
        try:
            engine = pyttsx3.init()
            engine.say(text)
            engine.runAndWait()
        except:
            pass
    
    thread = threading.Thread(target=speak)
    thread.daemon = True
    thread.start()
    return []


def play_audio_files(file_paths):
    """Read and play audio files"""
    def play_files():
        if not pygame.mixer.get_init():
            pygame.mixer.init()
        
        for file_path in file_paths:
            if os.path.exists(file_path):
                pygame.mixer.music.load(file_path)
                pygame.mixer.music.play()
                
                while pygame.mixer.music.get_busy():
                    time.sleep(0.1)
                
                pygame.mixer.music.stop()
                pygame.mixer.music.unload()
                time.sleep(0.2)
    
    play_thread = threading.Thread(target=play_files)
    play_thread.daemon = True
    play_thread.start()


def text_to_speech(text, output_folder="audio_files"):
    """Complete TTS function - save and play"""
    files = save_audio_file(text, output_folder)
    if files:
        play_audio_files(files)
    return files