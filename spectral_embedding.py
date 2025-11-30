"""
Spectral Embedding Module for CCDG Steganography

This module implements adaptive data embedding in the graph spectral domain.
"""

import numpy as np
from ccdg_graph import CCDGGraph
import utils


class SpectralEmbedding:
    """
    Adaptive spectral embedding for steganography.
    """
    
    def __init__(self, cover_image, k_eigenvectors=100, 
                 min_freq_ratio=0.2, max_freq_ratio=0.8,
                 alpha=0.1):
        """
        Initialize spectral embedding.
        
        Args:
            cover_image: Cover image as numpy array
            k_eigenvectors: Number of eigenvectors to compute
            min_freq_ratio: Minimum frequency band ratio for embedding
            max_freq_ratio: Maximum frequency band ratio for embedding
            alpha: Embedding strength parameter
        """
        self.cover_image = cover_image.astype(float)
        self.k_eigenvectors = k_eigenvectors
        self.min_freq_ratio = min_freq_ratio
        self.max_freq_ratio = max_freq_ratio
        self.alpha = alpha
        
        # Initialize CCDG
        self.graph = CCDGGraph(cover_image)
        
        # Storage for embedding metadata
        self.embedding_bands = None
        self.original_coefficients = None
        self.modified_coefficients = None
        
    def prepare_embedding(self):
        """
        Prepare the graph and identify embedding locations.
        """
        print("Preparing spectral embedding...")
        
        # Build graph and compute spectral decomposition
        self.graph.build_graph()
        self.graph.compute_laplacian()
        self.graph.spectral_decomposition(k=self.k_eigenvectors)
        
        # Analyze spectral energy
        analysis = self.graph.analyze_spectral_energy()
        self.original_coefficients = analysis['coefficients']
        
        # Select embedding bands
        self.embedding_bands = self.graph.get_embedding_bands(
            self.min_freq_ratio, self.max_freq_ratio
        )
        
        print(f"Ready to embed in {len(self.embedding_bands)} spectral bands.")
        
    def embed_message(self, message):
        """
        Embed a message into the cover image using spectral embedding.
        
        Args:
            message: String message to embed
            
        Returns:
            Stego image as numpy array
        """
        # Convert message to bits with length header
        message_bits = utils.text_to_bits(message)
        message_bits = utils.add_length_header(message_bits)
        
        print(f"Embedding {len(message_bits)} bits...")
        
        # Prepare if not already done
        if self.embedding_bands is None:
            self.prepare_embedding()
        
        # Check capacity
        capacity = len(self.embedding_bands)
        if len(message_bits) > capacity:
            raise ValueError(f"Message too long! Maximum capacity: {capacity} bits, message: {len(message_bits)} bits")
        
        # Copy original coefficients
        self.modified_coefficients = self.original_coefficients.copy()
        
        # Embed bits into selected spectral coefficients
        for i, bit in enumerate(message_bits):
            if i >= len(self.embedding_bands):
                break
            
            band_idx = self.embedding_bands[i]
            original_coeff = self.original_coefficients[band_idx]
            
            # Adaptive embedding based on coefficient magnitude
            strength = self.alpha * (1 + np.abs(original_coeff) * 0.01)
            
            if bit == '1':
                self.modified_coefficients[band_idx] = original_coeff + strength
            else:
                self.modified_coefficients[band_idx] = original_coeff - strength
        
        # Reconstruct image from modified coefficients
        stego_image = self.graph.reconstruct_from_spectral(self.modified_coefficients)
        
        # Clip to valid range
        stego_image = np.clip(stego_image, 0, 255)
        
        print(f"Embedding complete.")
        
        return stego_image
    
    def get_capacity(self):
        """
        Get the maximum embedding capacity.
        
        Returns:
            Maximum number of bits that can be embedded
        """
        if self.embedding_bands is None:
            self.prepare_embedding()
        
        # Subtract header size (32 bits)
        return len(self.embedding_bands) - 32
    
    def get_embedding_locations_heatmap(self):
        """
        Generate a heatmap showing embedding locations.
        
        Returns:
            Heatmap array
        """
        if self.embedding_bands is None:
            return None
        
        heatmap = np.zeros(len(self.graph.eigenvalues))
        heatmap[self.embedding_bands] = 1.0
        
        return heatmap


class AdaptiveSpectralEmbedding(SpectralEmbedding):
    """
    Enhanced version with adaptive embedding based on local image complexity.
    """
    
    def __init__(self, cover_image, k_eigenvectors=100,
                 min_freq_ratio=0.2, max_freq_ratio=0.8,
                 alpha=0.1):
        super().__init__(cover_image, k_eigenvectors, 
                        min_freq_ratio, max_freq_ratio, alpha)
        
    def compute_complexity_weights(self):
        """
        Compute complexity weights for adaptive embedding.
        
        Higher complexity regions can tolerate more embedding.
        
        Returns:
            Weight array for each spectral coefficient
        """
        # Analyze spectral energy
        analysis = self.graph.analyze_spectral_energy()
        energy = analysis['normalized_energy']
        
        # Higher energy coefficients get higher weights
        weights = np.sqrt(energy + 1e-6)
        weights = weights / np.max(weights)
        
        return weights
    
    def embed_message_adaptive(self, message):
        """
        Embed message with adaptive strength based on local complexity.
        
        Args:
            message: String message to embed
            
        Returns:
            Stego image
        """
        # Convert message to bits with length header
        message_bits = utils.text_to_bits(message)
        message_bits = utils.add_length_header(message_bits)
        
        print(f"Adaptive embedding {len(message_bits)} bits...")
        
        # Prepare if not already done
        if self.embedding_bands is None:
            self.prepare_embedding()
        
        # Check capacity
        capacity = len(self.embedding_bands)
        if len(message_bits) > capacity:
            raise ValueError(f"Message too long! Maximum capacity: {capacity} bits, message: {len(message_bits)} bits")
        
        # Compute complexity weights
        complexity_weights = self.compute_complexity_weights()
        
        # Copy original coefficients
        self.modified_coefficients = self.original_coefficients.copy()
        
        # Embed bits with adaptive strength
        for i, bit in enumerate(message_bits):
            if i >= len(self.embedding_bands):
                break
            
            band_idx = self.embedding_bands[i]
            original_coeff = self.original_coefficients[band_idx]
            
            # Adaptive strength based on coefficient magnitude and complexity
            base_strength = self.alpha * (1 + np.abs(original_coeff) * 0.01)
            adaptive_strength = base_strength * (0.5 + 0.5 * complexity_weights[band_idx])
            
            if bit == '1':
                self.modified_coefficients[band_idx] = original_coeff + adaptive_strength
            else:
                self.modified_coefficients[band_idx] = original_coeff - adaptive_strength
        
        # Reconstruct image from modified coefficients
        stego_image = self.graph.reconstruct_from_spectral(self.modified_coefficients)
        
        # Clip to valid range
        stego_image = np.clip(stego_image, 0, 255)
        
        print(f"Adaptive embedding complete.")
        
        return stego_image


class BlockBasedSpectralEmbedding:
    """
    Block-based spectral embedding for faster processing of large images.
    """
    
    def __init__(self, cover_image, block_size=8, alpha=0.1):
        """
        Initialize block-based embedding.
        
        Args:
            cover_image: Cover image
            block_size: Size of blocks for processing
            alpha: Embedding strength
        """
        self.cover_image = cover_image.astype(float)
        self.block_size = block_size
        self.alpha = alpha
        self.height, self.width, self.channels = cover_image.shape
        
        # Calculate number of blocks
        self.blocks_h = self.height // block_size
        self.blocks_w = self.width // block_size
        
    def embed_message(self, message):
        """
        Embed message using block-based spectral approach.
        
        Args:
            message: Message to embed
            
        Returns:
            Stego image
        """
        message_bits = utils.text_to_bits(message)
        message_bits = utils.add_length_header(message_bits)
        
        print(f"Block-based embedding {len(message_bits)} bits...")
        
        stego_image = self.cover_image.copy()
        bit_idx = 0
        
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
                
                block = self.cover_image[y_start:y_end, x_start:x_end, :]
                
                # Create mini graph for block
                graph = CCDGGraph(block)
                graph.build_graph()
                graph.compute_laplacian()
                graph.spectral_decomposition(k=min(20, graph.num_nodes - 2))
                
                # Get coefficients
                coefficients = graph.get_spectral_coefficients()
                
                # Embed bit in mid-frequency coefficient
                embed_idx = len(coefficients) // 2
                
                if message_bits[bit_idx] == '1':
                    coefficients[embed_idx] += self.alpha
                else:
                    coefficients[embed_idx] -= self.alpha
                
                # Reconstruct block
                modified_block = graph.reconstruct_from_spectral(coefficients)
                modified_block = np.clip(modified_block, 0, 255)
                
                # Place back in image
                stego_image[y_start:y_end, x_start:x_end, :] = modified_block
                
                bit_idx += 1
        
        print(f"Block-based embedding complete. Embedded {bit_idx} bits.")
        
        return stego_image
    
    def get_capacity(self):
        """
        Get embedding capacity.
        
        Returns:
            Maximum bits that can be embedded
        """
        # One bit per block, minus header
        return self.blocks_h * self.blocks_w - 32
