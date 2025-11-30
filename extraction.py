"""
Extraction Module for CCDG Steganography

This module implements message extraction from stego images.
"""

import numpy as np
from ccdg_graph import CCDGGraph
import utils


class SpectralExtractor:
    """
    Extract hidden messages from stego images using spectral analysis.
    """
    
    def __init__(self, stego_image, k_eigenvectors=100,
                 min_freq_ratio=0.2, max_freq_ratio=0.8):
        """
        Initialize extractor.
        
        Args:
            stego_image: Stego image as numpy array
            k_eigenvectors: Number of eigenvectors (must match embedding)
            min_freq_ratio: Minimum frequency ratio (must match embedding)
            max_freq_ratio: Maximum frequency ratio (must match embedding)
        """
        self.stego_image = stego_image.astype(float)
        self.k_eigenvectors = k_eigenvectors
        self.min_freq_ratio = min_freq_ratio
        self.max_freq_ratio = max_freq_ratio
        
        # Initialize CCDG
        self.graph = CCDGGraph(stego_image)
        
        # Storage
        self.embedding_bands = None
        self.coefficients = None
        
    def prepare_extraction(self):
        """
        Prepare the graph for extraction.
        """
        print("Preparing extraction...")
        
        # Build graph and compute spectral decomposition
        self.graph.build_graph()
        self.graph.compute_laplacian()
        self.graph.spectral_decomposition(k=self.k_eigenvectors)
        
        # Get spectral coefficients
        analysis = self.graph.analyze_spectral_energy()
        self.coefficients = analysis['coefficients']
        
        # Select embedding bands (same as during embedding)
        self.embedding_bands = self.graph.get_embedding_bands(
            self.min_freq_ratio, self.max_freq_ratio
        )
        
        print(f"Ready to extract from {len(self.embedding_bands)} spectral bands.")
    
    def extract_message(self, reference_image=None):
        """
        Extract message from stego image.
        
        Args:
            reference_image: Optional reference (cover) image for differential extraction
            
        Returns:
            Extracted message string
        """
        # Prepare if not already done
        if self.embedding_bands is None:
            self.prepare_extraction()
        
        print("Extracting message...")
        
        # If reference image provided, use differential extraction
        if reference_image is not None:
            return self._extract_with_reference(reference_image)
        else:
            return self._extract_blind()
    
    def _extract_blind(self):
        """
        Blind extraction without reference image.
        
        Uses threshold-based bit detection.
        
        Returns:
            Extracted message string
        """
        # Extract bits from embedding bands
        extracted_bits = []
        
        # Read length header first
        header_bits = []
        for i in range(32):
            if i >= len(self.embedding_bands):
                break
            
            band_idx = self.embedding_bands[i]
            coeff = self.coefficients[band_idx]
            
            # Simple threshold at zero
            # Positive -> likely embedded '1', Negative -> likely embedded '0'
            if coeff > 0:
                header_bits.append('1')
            else:
                header_bits.append('0')
        
        if len(header_bits) < 32:
            return ""
        
        # Decode length
        header_string = ''.join(header_bits)
        message_length = int(header_string, 2)
        
        print(f"Detected message length: {message_length} bits")
        
        # Extract message bits
        total_bits_needed = 32 + message_length
        
        for i in range(32, min(total_bits_needed, len(self.embedding_bands))):
            band_idx = self.embedding_bands[i]
            coeff = self.coefficients[band_idx]
            
            if coeff > 0:
                extracted_bits.append('1')
            else:
                extracted_bits.append('0')
        
        # Convert bits to text
        bits_string = ''.join(extracted_bits)
        message = utils.bits_to_text(bits_string)
        
        print(f"Extraction complete. Extracted {len(extracted_bits)} bits.")
        
        return message
    
    def _extract_with_reference(self, reference_image):
        """
        Differential extraction using reference cover image.
        
        More accurate than blind extraction.
        
        Args:
            reference_image: Original cover image
            
        Returns:
            Extracted message string
        """
        print("Using differential extraction with reference image...")
        
        # Build reference graph
        ref_graph = CCDGGraph(reference_image)
        ref_graph.build_graph()
        ref_graph.compute_laplacian()
        ref_graph.spectral_decomposition(k=self.k_eigenvectors)
        
        # Get reference coefficients
        ref_analysis = ref_graph.analyze_spectral_energy()
        ref_coefficients = ref_analysis['coefficients']
        
        # Extract bits by comparing coefficients
        extracted_bits = []
        
        # Read length header
        header_bits = []
        for i in range(32):
            if i >= len(self.embedding_bands):
                break
            
            band_idx = self.embedding_bands[i]
            stego_coeff = self.coefficients[band_idx]
            ref_coeff = ref_coefficients[band_idx]
            
            # Check if coefficient increased or decreased
            if stego_coeff > ref_coeff:
                header_bits.append('1')
            else:
                header_bits.append('0')
        
        if len(header_bits) < 32:
            return ""
        
        # Decode length
        header_string = ''.join(header_bits)
        message_length = int(header_string, 2)
        
        print(f"Detected message length: {message_length} bits")
        
        # Extract message bits
        total_bits_needed = 32 + message_length
        
        for i in range(32, min(total_bits_needed, len(self.embedding_bands))):
            band_idx = self.embedding_bands[i]
            stego_coeff = self.coefficients[band_idx]
            ref_coeff = ref_coefficients[band_idx]
            
            if stego_coeff > ref_coeff:
                extracted_bits.append('1')
            else:
                extracted_bits.append('0')
        
        # Convert bits to text
        bits_string = ''.join(extracted_bits)
        message = utils.bits_to_text(bits_string)
        
        print(f"Differential extraction complete. Extracted {len(extracted_bits)} bits.")
        
        return message


class BlockBasedExtractor:
    """
    Extract messages from block-based spectral embedding.
    """
    
    def __init__(self, stego_image, block_size=8):
        """
        Initialize block-based extractor.
        
        Args:
            stego_image: Stego image
            block_size: Block size (must match embedding)
        """
        self.stego_image = stego_image.astype(float)
        self.block_size = block_size
        self.height, self.width, self.channels = stego_image.shape
        
        # Calculate number of blocks
        self.blocks_h = self.height // block_size
        self.blocks_w = self.width // block_size
    
    def extract_message(self, reference_image=None):
        """
        Extract message from block-based embedding.
        
        Args:
            reference_image: Optional reference image
            
        Returns:
            Extracted message string
        """
        print("Block-based extraction...")
        
        extracted_bits = []
        
        # Read length header first (32 blocks)
        header_bits = []
        block_count = 0
        
        for i in range(self.blocks_h):
            for j in range(self.blocks_w):
                if block_count >= 32:
                    break
                
                # Extract block
                y_start = i * self.block_size
                y_end = y_start + self.block_size
                x_start = j * self.block_size
                x_end = x_start + self.block_size
                
                block = self.stego_image[y_start:y_end, x_start:x_end, :]
                
                # Create mini graph
                graph = CCDGGraph(block)
                graph.build_graph()
                graph.compute_laplacian()
                graph.spectral_decomposition(k=min(20, graph.num_nodes - 2))
                
                # Get coefficients
                coefficients = graph.get_spectral_coefficients()
                
                # Extract bit from mid-frequency
                embed_idx = len(coefficients) // 2
                
                if reference_image is not None:
                    ref_block = reference_image[y_start:y_end, x_start:x_end, :]
                    ref_graph = CCDGGraph(ref_block)
                    ref_graph.build_graph()
                    ref_graph.compute_laplacian()
                    ref_graph.spectral_decomposition(k=min(20, ref_graph.num_nodes - 2))
                    ref_coefficients = ref_graph.get_spectral_coefficients()
                    
                    if coefficients[embed_idx] > ref_coefficients[embed_idx]:
                        header_bits.append('1')
                    else:
                        header_bits.append('0')
                else:
                    if coefficients[embed_idx] > 0:
                        header_bits.append('1')
                    else:
                        header_bits.append('0')
                
                block_count += 1
            
            if block_count >= 32:
                break
        
        if len(header_bits) < 32:
            return ""
        
        # Decode length
        header_string = ''.join(header_bits)
        message_length = int(header_string, 2)
        
        print(f"Detected message length: {message_length} bits")
        
        # Extract message bits
        total_bits_needed = 32 + message_length
        
        for i in range(self.blocks_h):
            for j in range(self.blocks_w):
                if block_count >= total_bits_needed:
                    break
                
                if block_count < 32:
                    block_count += 1
                    continue
                
                # Extract block
                y_start = i * self.block_size
                y_end = y_start + self.block_size
                x_start = j * self.block_size
                x_end = x_start + self.block_size
                
                block = self.stego_image[y_start:y_end, x_start:x_end, :]
                
                # Create mini graph
                graph = CCDGGraph(block)
                graph.build_graph()
                graph.compute_laplacian()
                graph.spectral_decomposition(k=min(20, graph.num_nodes - 2))
                
                # Get coefficients
                coefficients = graph.get_spectral_coefficients()
                
                # Extract bit
                embed_idx = len(coefficients) // 2
                
                if reference_image is not None:
                    ref_block = reference_image[y_start:y_end, x_start:x_end, :]
                    ref_graph = CCDGGraph(ref_block)
                    ref_graph.build_graph()
                    ref_graph.compute_laplacian()
                    ref_graph.spectral_decomposition(k=min(20, ref_graph.num_nodes - 2))
                    ref_coefficients = ref_graph.get_spectral_coefficients()
                    
                    if coefficients[embed_idx] > ref_coefficients[embed_idx]:
                        extracted_bits.append('1')
                    else:
                        extracted_bits.append('0')
                else:
                    if coefficients[embed_idx] > 0:
                        extracted_bits.append('1')
                    else:
                        extracted_bits.append('0')
                
                block_count += 1
            
            if block_count >= total_bits_needed:
                break
        
        # Convert bits to text
        bits_string = ''.join(extracted_bits)
        message = utils.bits_to_text(bits_string)
        
        print(f"Block-based extraction complete. Extracted {len(extracted_bits)} bits.")
        
        return message
