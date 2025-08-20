import speech_recognition as sr
import pyttsx3
import threading
import os
import tempfile
import time
from gtts import gTTS
import pygame
import re
from uuid import uuid4

recognizer = sr.Recognizer()

def speech_to_text(audio_file_path):
    """Convert speech to text using Google Speech Recognition"""
    try:
        with sr.AudioFile(audio_file_path) as source:
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.record(source)
            text = recognizer.recognize_google(audio, language='vi-VN')
            return text
            
    except sr.UnknownValueError:
        return None
    except sr.RequestError as e:
        print(f"Speech recognition service error: {e}")
        return None
    except Exception as e:
        print(f"Speech recognition error: {str(e)}")
        return None

fallback_engine = None
speech_id = None

def get_speech_id():
    return speech_id

def text_to_speech(self, text):
    global speech_id
    current_speech_id = uuid4()
    speech_id = current_speech_id

    print(f"Text: {text}")
    """Convert text to speech using Google TTS for Vietnamese"""
    try:
        text.replace("*", "")
        # Use Google TTS for better Vietnamese pronunciation
        def speak_vietnamese():
            temp_file_path = None
            
            # Split text by a list of delimiters while keeping them
            # This helps a little with natural pauses.
            delimiter_pattern = r"(?:[.?!:])"
            parts = re.split(delimiter_pattern, text)
            sentences = parts = [p.strip() for p in parts]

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

            if current_speech_id != get_speech_id():
                return

            print("sentence =", cleaned_sentences)
            try:
                # Initialize pygame mixer
                pygame.mixer.init()
                
                # Generate and save all TTS files first
                tts_files = []
                for i, sentence in enumerate(cleaned_sentences):
                    print(f"currid: {current_speech_id}, globalid: {get_speech_id()}")
                    if current_speech_id != get_speech_id():
                        break

                    print("sentence =", sentence)
                    # Create Google TTS object with Vietnamese
                    tts = gTTS(text=sentence, lang='vi', slow=False)
                    # Use a unique temporary file path for each part
                    temp_fd, temp_file_path = tempfile.mkstemp(suffix=f"_{i}.mp3")
                    os.close(temp_fd)
                    # Save TTS to file
                    tts.save(temp_file_path)
                    tts_files.append(temp_file_path)
                
                # Verify file exists
                    if os.path.exists(temp_file_path):
                        # Play using pygame
                        pygame.mixer.music.load(temp_file_path)
                        pygame.mixer.music.play()
                        
                        print("pygame play =", sentence)
                        
                        # Wait for playback to finish
                        while pygame.mixer.music.get_busy():
                            if current_speech_id != get_speech_id():
                                pygame.mixer.music.stop()
                                break
                            time.sleep(0.1)
                        
                        print("pygame not finish =", sentence)
                        
                        # Stop and unload the music completely
                        pygame.mixer.music.stop()
                        pygame.mixer.music.unload()  # This releases the file handle
                        time.sleep(0.2)  # Give more time for the file to be released
                    else:
                        raise FileNotFoundError(f"TTS file not created: {temp_file_path}")
                print("TTS files:", tts_files)
                    
            except Exception as e:
                # Fallback to pyttsx3 - create new engine to avoid run loop conflict
                try:
                    global fallback_engine
                    fallback_engine = pyttsx3.init()
                    voices = fallback_engine.getProperty('voices')
                    for voice in voices:
                        if 'vi' in voice.id.lower() or 'vietnam' in voice.name.lower():
                            fallback_engine.setProperty('voice', voice.id)
                            break
                    fallback_engine.say(text)
                    fallback_engine.runAndWait()
                    fallback_engine.stop()
                except Exception as e2:
                    print(f"Fallback TTS error: {str(e2)}")
            
            finally:
                for temp_file_path in tts_files:
                    # Clean up temporary file with better error handling
                    if temp_file_path and os.path.exists(temp_file_path):
                        # Schedule deletion after a delay to ensure file is released
                        def delayed_cleanup():
                            time.sleep(0.5)  # Wait for file to be fully released
                            for attempt in range(5):  # More attempts
                                try:
                                    if os.path.exists(temp_file_path):
                                        os.unlink(temp_file_path)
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
        
        # Run in separate thread
        tts_thread = threading.Thread(target=speak_vietnamese)
        tts_thread.daemon = True
        tts_thread.start()
        
    except Exception as e:
        print(f"Text-to-speech error: {str(e)}")
        # Final fallback
        try:
            global fallback_engine
            fallback_engine = pyttsx3.init()
            voices = fallback_engine.getProperty('voices')
            for voice in voices:
                if 'vi' in voice.id.lower() or 'vietnam' in voice.name.lower():
                    fallback_engine.setProperty('voice', voice.id)
                    break
            fallback_engine.say(text)
            fallback_engine.runAndWait()
            fallback_engine.stop()
        except:
            print("All TTS methods failed")

def stop_speech():
    global fallback_engine
    global speech_id
    speech_id = uuid4()
    try: 
        if fallback_engine:
            fallback_engine.stop()
        pygame.mixer.music.stop()
        pygame.mixer.music.unload()
    except:
        print("Stop speech failed")
        