import os
from PIL import Image
import sys

def optimize_images(directory):
    """
    Optimize PNG and JPG images in the given directory.
    """
    print(f"Scanning {directory} for images to optimize...")
    
    total_saved = 0
    
    for filename in os.listdir(directory):
        if filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            filepath = os.path.join(directory, filename)
            try:
                original_size = os.path.getsize(filepath)
                
                # Skip if small enough (e.g. < 500KB)
                if original_size < 500 * 1024:
                    print(f"Skipping {filename} (Size: {original_size/1024:.2f} KB) - already small")
                    continue
                
                print(f"Optimizing {filename} (Size: {original_size/1024/1024:.2f} MB)...")
                
                with Image.open(filepath) as img:
                    # Resize if too large (e.g. > 2000px width)
                    if img.width > 2000:
                        ratio = 2000 / img.width
                        new_height = int(img.height * ratio)
                        img = img.resize((2000, new_height), Image.Resampling.LANCZOS)
                        print(f"  Resized to 2000px width")
                    
                    # Save with optimization
                    if filename.lower().endswith('.png'):
                        # Optimize PNG
                        img.save(filepath, "PNG", optimize=True)
                    else:
                        # Optimize JPG
                        img.save(filepath, "JPEG", quality=85, optimize=True)
                
                new_size = os.path.getsize(filepath)
                saved = original_size - new_size
                total_saved += saved
                print(f"  Done. New size: {new_size/1024/1024:.2f} MB. Saved: {saved/1024/1024:.2f} MB")
                
            except Exception as e:
                print(f"Error optimizing {filename}: {e}")

    print(f"\nTotal space saved: {total_saved/1024/1024:.2f} MB")

if __name__ == "__main__":
    target_dir = r"e:\forever\Autograph.ai\frontend\public"
    optimize_images(target_dir)
