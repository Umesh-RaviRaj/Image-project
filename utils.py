"""
Utility Functions for CCDG Steganography System
"""

import numpy as np
from PIL import Image
import matplotlib.pyplot as plt


def load_image(image_path):
    """
    Load an image and convert to numpy array.
    
    Args:
        image_path: Path to the image file
        
    Returns:
        numpy array of shape (H, W, C) with values in [0, 255]
    """
    img = Image.open(image_path)
    if img.mode != 'RGB':
        img = img.convert('RGB')
    return np.array(img)


def save_image(image_array, output_path):
    """
    Save numpy array as image.
    
    Args:
        image_array: numpy array of shape (H, W, C)
        output_path: Path to save the image
    """
    image_array = np.clip(image_array, 0, 255).astype(np.uint8)
    img = Image.fromarray(image_array)
    img.save(output_path)


def text_to_bits(text):
    """
    Convert text to binary string.
    
    Args:
        text: String to convert
        
    Returns:
        Binary string
    """
    bits = []
    for char in text:
        bits.append(format(ord(char), '08b'))
    return ''.join(bits)


def bits_to_text(bits):
    """
    Convert binary string to text.
    
    Args:
        bits: Binary string (multiple of 8)
        
    Returns:
        Decoded text string
    """
    text = []
    for i in range(0, len(bits), 8):
        byte = bits[i:i+8]
        if len(byte) == 8:
            text.append(chr(int(byte, 2)))
    return ''.join(text)


def bytes_to_bits(data):
    """
    Convert bytes to binary string.
    
    Args:
        data: Bytes object
        
    Returns:
        Binary string
    """
    bits = []
    for byte in data:
        bits.append(format(byte, '08b'))
    return ''.join(bits)


def bits_to_bytes(bits):
    """
    Convert binary string to bytes.
    
    Args:
        bits: Binary string
        
    Returns:
        Bytes object
    """
    # Pad to multiple of 8
    remainder = len(bits) % 8
    if remainder != 0:
        bits += '0' * (8 - remainder)
    
    byte_list = []
    for i in range(0, len(bits), 8):
        byte = bits[i:i+8]
        byte_list.append(int(byte, 2))
    return bytes(byte_list)


def calculate_psnr(original, modified):
    """
    Calculate Peak Signal-to-Noise Ratio.
    
    Args:
        original: Original image array
        modified: Modified image array
        
    Returns:
        PSNR value in dB
    """
    mse = np.mean((original.astype(float) - modified.astype(float)) ** 2)
    if mse == 0:
        return float('inf')
    max_pixel = 255.0
    psnr = 20 * np.log10(max_pixel / np.sqrt(mse))
    return psnr


def calculate_ssim(original, modified):
    """
    Calculate Structural Similarity Index.
    
    Args:
        original: Original image array
        modified: Modified image array
        
    Returns:
        SSIM value in [0, 1]
    """
    from skimage.metrics import structural_similarity
    
    # Convert to grayscale if color
    if len(original.shape) == 3:
        ssim_total = 0
        for channel in range(original.shape[2]):
            ssim_total += structural_similarity(
                original[:, :, channel],
                modified[:, :, channel],
                data_range=255
            )
        return ssim_total / original.shape[2]
    else:
        return structural_similarity(original, modified, data_range=255)


def calculate_ber(original_bits, extracted_bits):
    """
    Calculate Bit Error Rate.
    
    Args:
        original_bits: Original binary string
        extracted_bits: Extracted binary string
        
    Returns:
        BER as a fraction
    """
    min_len = min(len(original_bits), len(extracted_bits))
    errors = sum(1 for i in range(min_len) if original_bits[i] != extracted_bits[i])
    return errors / min_len if min_len > 0 else 1.0


def plot_images(images, titles, figsize=(15, 5), cmap=None):
    """
    Plot multiple images side by side.
    
    Args:
        images: List of image arrays
        titles: List of titles
        figsize: Figure size
        cmap: Colormap (None for RGB)
    """
    n = len(images)
    fig, axes = plt.subplots(1, n, figsize=figsize)
    if n == 1:
        axes = [axes]
    
    for ax, img, title in zip(axes, images, titles):
        if cmap:
            ax.imshow(img, cmap=cmap)
        else:
            ax.imshow(img)
        ax.set_title(title)
        ax.axis('off')
    
    plt.tight_layout()
    return fig


def plot_difference_map(original, stego):
    """
    Plot the difference between original and stego images.
    
    Args:
        original: Original image array
        stego: Stego image array
        
    Returns:
        Figure object
    """
    diff = np.abs(original.astype(float) - stego.astype(float))
    diff_normalized = (diff / diff.max() * 255).astype(np.uint8) if diff.max() > 0 else diff
    
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    axes[0].imshow(original)
    axes[0].set_title('Original Image')
    axes[0].axis('off')
    
    axes[1].imshow(stego)
    axes[1].set_title('Stego Image')
    axes[1].axis('off')
    
    im = axes[2].imshow(np.mean(diff, axis=2) if len(diff.shape) == 3 else diff, cmap='hot')
    axes[2].set_title('Difference Map (Amplified)')
    axes[2].axis('off')
    plt.colorbar(im, ax=axes[2])
    
    plt.tight_layout()
    return fig


def add_length_header(message_bits, header_size=32):
    """
    Add length header to message bits.
    
    Args:
        message_bits: Binary string of message
        header_size: Size of header in bits
        
    Returns:
        Binary string with header
    """
    length = len(message_bits)
    header = format(length, f'0{header_size}b')
    return header + message_bits


def extract_length_header(bits, header_size=32):
    """
    Extract length from header.
    
    Args:
        bits: Binary string with header
        header_size: Size of header in bits
        
    Returns:
        Tuple of (message_length, remaining_bits)
    """
    if len(bits) < header_size:
        return 0, bits
    
    header = bits[:header_size]
    message_length = int(header, 2)
    return message_length, bits[header_size:]


def create_sample_image(size=(256, 256, 3)):
    """
    Create a sample test image with various patterns.
    
    Args:
        size: Tuple of (height, width, channels)
        
    Returns:
        numpy array
    """
    h, w, c = size
    img = np.zeros((h, w, c), dtype=np.uint8)
    
    # Create gradient and patterns
    for i in range(h):
        for j in range(w):
            img[i, j, 0] = int(255 * i / h)  # Red gradient
            img[i, j, 1] = int(255 * j / w)  # Green gradient
            img[i, j, 2] = int(128 + 127 * np.sin(i/10) * np.cos(j/10))  # Blue pattern
    
    return img


def normalize_image(image):
    """
    Normalize image to [0, 1] range.
    
    Args:
        image: Image array
        
    Returns:
        Normalized image
    """
    return image.astype(float) / 255.0


def denormalize_image(image):
    """
    Denormalize image from [0, 1] to [0, 255].
    
    Args:
        image: Normalized image array
        
    Returns:
        Denormalized image
    """
    return np.clip(image * 255, 0, 255).astype(np.uint8)
