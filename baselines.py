"""
Baseline Steganography Methods

This module implements classical steganography techniques for comparison:
- Least Significant Bit (LSB) embedding
- DCT (Discrete Cosine Transform) based embedding
"""

import numpy as np
from scipy.fftpack import dct, idct
import utils


class LSBSteganography:
    """
    Least Significant Bit (LSB) steganography.
    
    Embeds data in the least significant bits of pixel values.
    """
    
    def __init__(self, cover_image, num_lsb_bits=1):
        """
        Initialize LSB steganography.
        
        Args:
            cover_image: Cover image as numpy array
            num_lsb_bits: Number of LSB bits to use (1-3)
        """
        self.cover_image = cover_image.astype(np.uint8)
        self.num_lsb_bits = num_lsb_bits
        self.height, self.width, self.channels = cover_image.shape
    
    def embed_message(self, message):
        """
        Embed message using LSB technique.
        
        Args:
            message: String message to embed
            
        Returns:
            Stego image
        """
        # Convert message to bits with length header
        message_bits = utils.text_to_bits(message)
        message_bits = utils.add_length_header(message_bits)
        
        print(f"LSB embedding {len(message_bits)} bits using {self.num_lsb_bits} LSB(s)...")
        
        # Check capacity
        capacity = self.get_capacity()
        if len(message_bits) > capacity:
            raise ValueError(f"Message too long! Capacity: {capacity} bits, message: {len(message_bits)} bits")
        
        # Flatten image
        stego_image = self.cover_image.copy()
        flat_image = stego_image.flatten()
        
        # Create bit mask
        mask = (0xFF << self.num_lsb_bits) & 0xFF
        
        # Embed bits
        bit_idx = 0
        for i in range(len(flat_image)):
            if bit_idx >= len(message_bits):
                break
            
            # Clear LSBs
            pixel_val = flat_image[i] & mask
            
            # Extract bits to embed
            bits_to_embed = 0
            for j in range(self.num_lsb_bits):
                if bit_idx < len(message_bits):
                    if message_bits[bit_idx] == '1':
                        bits_to_embed |= (1 << (self.num_lsb_bits - 1 - j))
                    bit_idx += 1
            
            # Embed bits
            flat_image[i] = pixel_val | bits_to_embed
        
        # Reshape back
        stego_image = flat_image.reshape(self.height, self.width, self.channels)
        
        print(f"LSB embedding complete. Embedded {bit_idx} bits.")
        
        return stego_image
    
    def extract_message(self, stego_image):
        """
        Extract message from stego image using LSB.
        
        Args:
            stego_image: Stego image
            
        Returns:
            Extracted message string
        """
        print("LSB extraction...")
        
        # Flatten image
        flat_image = stego_image.flatten()
        
        # Create bit mask for extraction
        mask = (1 << self.num_lsb_bits) - 1
        
        # Extract bits
        extracted_bits = []
        
        # First extract header (32 bits)
        bits_needed = 32
        pixel_idx = 0
        
        while len(extracted_bits) < bits_needed and pixel_idx < len(flat_image):
            pixel_val = flat_image[pixel_idx]
            lsb_bits = pixel_val & mask
            
            # Extract individual bits
            for j in range(self.num_lsb_bits):
                if len(extracted_bits) < bits_needed:
                    bit = (lsb_bits >> (self.num_lsb_bits - 1 - j)) & 1
                    extracted_bits.append(str(bit))
            
            pixel_idx += 1
        
        if len(extracted_bits) < 32:
            return ""
        
        # Decode length
        header_string = ''.join(extracted_bits[:32])
        message_length = int(header_string, 2)
        
        print(f"Detected message length: {message_length} bits")
        
        # Extract message bits
        bits_needed = 32 + message_length
        
        while len(extracted_bits) < bits_needed and pixel_idx < len(flat_image):
            pixel_val = flat_image[pixel_idx]
            lsb_bits = pixel_val & mask
            
            # Extract individual bits
            for j in range(self.num_lsb_bits):
                if len(extracted_bits) < bits_needed:
                    bit = (lsb_bits >> (self.num_lsb_bits - 1 - j)) & 1
                    extracted_bits.append(str(bit))
            
            pixel_idx += 1
        
        # Convert to text
        message_bits = ''.join(extracted_bits[32:32+message_length])
        message = utils.bits_to_text(message_bits)
        
        print(f"LSB extraction complete. Extracted {len(message_bits)} bits.")
        
        return message
    
    def get_capacity(self):
        """
        Get maximum embedding capacity.
        
        Returns:
            Maximum bits that can be embedded
        """
        total_pixels = self.height * self.width * self.channels
        # Subtract header size (32 bits)
        return total_pixels * self.num_lsb_bits - 32


class DCTSteganography:
    """
    DCT-based steganography.
    
    Embeds data in DCT coefficients of image blocks.
    """
    
    def __init__(self, cover_image, block_size=8, alpha=10):
        """
        Initialize DCT steganography.
        
        Args:
            cover_image: Cover image as numpy array
            block_size: Size of DCT blocks
            alpha: Embedding strength
        """
        self.cover_image = cover_image.astype(float)
        self.block_size = block_size
        self.alpha = alpha
        self.height, self.width, self.channels = cover_image.shape
        
        # Calculate number of blocks
        self.blocks_h = self.height // block_size
        self.blocks_w = self.width // block_size
    
    def dct2(self, block):
        """
        2D DCT.
        
        Args:
            block: 2D array
            
        Returns:
            DCT coefficients
        """
        return dct(dct(block.T, norm='ortho').T, norm='ortho')
    
    def idct2(self, block):
        """
        2D inverse DCT.
        
        Args:
            block: DCT coefficients
            
        Returns:
            Spatial domain block
        """
        return idct(idct(block.T, norm='ortho').T, norm='ortho')
    
    def embed_message(self, message):
        """
        Embed message using DCT.
        
        Args:
            message: String message
            
        Returns:
            Stego image
        """
        # Convert message to bits with length header
        message_bits = utils.text_to_bits(message)
        message_bits = utils.add_length_header(message_bits)
        
        print(f"DCT embedding {len(message_bits)} bits...")
        
        # Check capacity
        capacity = self.get_capacity()
        if len(message_bits) > capacity:
            raise ValueError(f"Message too long! Capacity: {capacity} bits, message: {len(message_bits)} bits")
        
        stego_image = self.cover_image.copy()
        bit_idx = 0
        
        # Process each channel
        for c in range(self.channels):
            if bit_idx >= len(message_bits):
                break
            
            channel = stego_image[:, :, c]
            
            # Process each block
            for i in range(self.blocks_h):
                for j in range(self.blocks_w):
                    if bit_idx >= len(message_bits):
                        break
                    
                    # Extract block
                    y_start = i * self.block_size
                    y_end = y_start + self.block_size
                    x_start = j * self.block_size
                    x_end = x_start + self.block_size
                    
                    block = channel[y_start:y_end, x_start:x_end]
                    
                    # Apply DCT
                    dct_block = self.dct2(block)
                    
                    # Embed bit in mid-frequency coefficient
                    # Use position (4, 4) as a mid-frequency location
                    coeff_y, coeff_x = self.block_size // 2, self.block_size // 2
                    
                    if message_bits[bit_idx] == '1':
                        dct_block[coeff_y, coeff_x] += self.alpha
                    else:
                        dct_block[coeff_y, coeff_x] -= self.alpha
                    
                    # Apply inverse DCT
                    modified_block = self.idct2(dct_block)
                    
                    # Place back in image
                    channel[y_start:y_end, x_start:x_end] = modified_block
                    
                    bit_idx += 1
                
                if bit_idx >= len(message_bits):
                    break
            
            stego_image[:, :, c] = channel
        
        # Clip to valid range
        stego_image = np.clip(stego_image, 0, 255)
        
        print(f"DCT embedding complete. Embedded {bit_idx} bits.")
        
        return stego_image
    
    def extract_message(self, stego_image, reference_image):
        """
        Extract message from stego image using DCT.
        
        Args:
            stego_image: Stego image
            reference_image: Original cover image (required for DCT)
            
        Returns:
            Extracted message string
        """
        print("DCT extraction...")
        
        stego_image = stego_image.astype(float)
        reference_image = reference_image.astype(float)
        
        extracted_bits = []
        
        # Extract header first (32 bits)
        header_bits = []
        
        for c in range(self.channels):
            if len(header_bits) >= 32:
                break
            
            stego_channel = stego_image[:, :, c]
            ref_channel = reference_image[:, :, c]
            
            # Process each block
            for i in range(self.blocks_h):
                for j in range(self.blocks_w):
                    if len(header_bits) >= 32:
                        break
                    
                    # Extract blocks
                    y_start = i * self.block_size
                    y_end = y_start + self.block_size
                    x_start = j * self.block_size
                    x_end = x_start + self.block_size
                    
                    stego_block = stego_channel[y_start:y_end, x_start:x_end]
                    ref_block = ref_channel[y_start:y_end, x_start:x_end]
                    
                    # Apply DCT
                    stego_dct = self.dct2(stego_block)
                    ref_dct = self.dct2(ref_block)
                    
                    # Extract bit from mid-frequency coefficient
                    coeff_y, coeff_x = self.block_size // 2, self.block_size // 2
                    
                    if stego_dct[coeff_y, coeff_x] > ref_dct[coeff_y, coeff_x]:
                        header_bits.append('1')
                    else:
                        header_bits.append('0')
                
                if len(header_bits) >= 32:
                    break
        
        if len(header_bits) < 32:
            return ""
        
        # Decode length
        header_string = ''.join(header_bits[:32])
        message_length = int(header_string, 2)
        
        print(f"Detected message length: {message_length} bits")
        
        # Extract message bits
        bits_needed = 32 + message_length
        extracted_bits = header_bits.copy()
        
        for c in range(self.channels):
            if len(extracted_bits) >= bits_needed:
                break
            
            stego_channel = stego_image[:, :, c]
            ref_channel = reference_image[:, :, c]
            
            # Process each block
            for i in range(self.blocks_h):
                for j in range(self.blocks_w):
                    if len(extracted_bits) >= bits_needed:
                        break
                    
                    if len(extracted_bits) < 32:
                        continue
                    
                    # Extract blocks
                    y_start = i * self.block_size
                    y_end = y_start + self.block_size
                    x_start = j * self.block_size
                    x_end = x_start + self.block_size
                    
                    stego_block = stego_channel[y_start:y_end, x_start:x_end]
                    ref_block = ref_channel[y_start:y_end, x_start:x_end]
                    
                    # Apply DCT
                    stego_dct = self.dct2(stego_block)
                    ref_dct = self.dct2(ref_block)
                    
                    # Extract bit
                    coeff_y, coeff_x = self.block_size // 2, self.block_size // 2
                    
                    if stego_dct[coeff_y, coeff_x] > ref_dct[coeff_y, coeff_x]:
                        extracted_bits.append('1')
                    else:
                        extracted_bits.append('0')
                
                if len(extracted_bits) >= bits_needed:
                    break
        
        # Convert to text
        message_bits = ''.join(extracted_bits[32:32+message_length])
        message = utils.bits_to_text(message_bits)
        
        print(f"DCT extraction complete. Extracted {len(message_bits)} bits.")
        
        return message
    
    def get_capacity(self):
        """
        Get maximum embedding capacity.
        
        Returns:
            Maximum bits that can be embedded
        """
        # One bit per block per channel, minus header
        total_blocks = self.blocks_h * self.blocks_w * self.channels
        return total_blocks - 32
