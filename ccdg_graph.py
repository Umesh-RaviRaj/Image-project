"""
Cross-Channel Dependency Graph (CCDG) Construction and Analysis

This module implements the graph-based representation of images where:
- Nodes represent pixel channels
- Edges capture cross-channel and spatial dependencies
- Graph Laplacian and spectral decomposition reveal frequency structure
"""

import numpy as np
from scipy.sparse import csr_matrix, diags
from scipy.sparse.linalg import eigsh
from scipy.spatial.distance import cdist


class CCDGGraph:
    """
    Cross-Channel Dependency Graph for image representation.
    """
    
    def __init__(self, image, spatial_radius=1, cross_channel_weight=1.0, 
                 spatial_weight=0.5, similarity_sigma=30.0):
        """
        Initialize CCDG graph from image.
        
        Args:
            image: numpy array of shape (H, W, C)
            spatial_radius: Radius for spatial neighbors
            cross_channel_weight: Weight for cross-channel edges
            spatial_weight: Weight for spatial edges
            similarity_sigma: Sigma for Gaussian similarity
        """
        self.image = image.astype(float)
        self.height, self.width, self.channels = image.shape
        self.spatial_radius = spatial_radius
        self.cross_channel_weight = cross_channel_weight
        self.spatial_weight = spatial_weight
        self.similarity_sigma = similarity_sigma
        
        # Total number of nodes (pixels × channels)
        self.num_nodes = self.height * self.width * self.channels
        
        # Build graph
        self.adjacency_matrix = None
        self.laplacian_matrix = None
        self.eigenvalues = None
        self.eigenvectors = None
        
    def build_graph(self, use_sparse=True):
        """
        Build the CCDG adjacency matrix.
        
        Args:
            use_sparse: Whether to use sparse matrix representation
        """
        print(f"Building CCDG graph for image {self.height}x{self.width}x{self.channels}...")
        
        # For efficiency, we'll use a sparse matrix representation
        edges = []
        weights = []
        
        # Flatten image for easier indexing
        flat_image = self.image.reshape(-1, self.channels)
        
        for y in range(self.height):
            for x in range(self.width):
                pixel_idx = y * self.width + x
                
                # 1. Cross-channel edges (within same spatial location)
                for c1 in range(self.channels):
                    node_idx1 = pixel_idx * self.channels + c1
                    
                    for c2 in range(c1 + 1, self.channels):
                        node_idx2 = pixel_idx * self.channels + c2
                        
                        # Compute similarity based on intensity difference
                        val1 = self.image[y, x, c1]
                        val2 = self.image[y, x, c2]
                        similarity = np.exp(-((val1 - val2) ** 2) / (2 * self.similarity_sigma ** 2))
                        weight = self.cross_channel_weight * similarity
                        
                        edges.append((node_idx1, node_idx2))
                        weights.append(weight)
                        edges.append((node_idx2, node_idx1))
                        weights.append(weight)
                
                # 2. Spatial edges (same channel, neighboring pixels)
                for dy in range(-self.spatial_radius, self.spatial_radius + 1):
                    for dx in range(-self.spatial_radius, self.spatial_radius + 1):
                        if dy == 0 and dx == 0:
                            continue
                        
                        ny, nx = y + dy, x + dx
                        if 0 <= ny < self.height and 0 <= nx < self.width:
                            neighbor_idx = ny * self.width + nx
                            
                            for c in range(self.channels):
                                node_idx1 = pixel_idx * self.channels + c
                                node_idx2 = neighbor_idx * self.channels + c
                                
                                # Spatial similarity based on intensity and distance
                                val1 = self.image[y, x, c]
                                val2 = self.image[ny, nx, c]
                                intensity_sim = np.exp(-((val1 - val2) ** 2) / (2 * self.similarity_sigma ** 2))
                                spatial_dist = np.sqrt(dx**2 + dy**2)
                                distance_weight = 1.0 / (1.0 + spatial_dist)
                                
                                weight = self.spatial_weight * intensity_sim * distance_weight
                                
                                edges.append((node_idx1, node_idx2))
                                weights.append(weight)
        
        # Build sparse adjacency matrix
        if edges:
            row_indices = [e[0] for e in edges]
            col_indices = [e[1] for e in edges]
            self.adjacency_matrix = csr_matrix(
                (weights, (row_indices, col_indices)),
                shape=(self.num_nodes, self.num_nodes)
            )
        else:
            self.adjacency_matrix = csr_matrix((self.num_nodes, self.num_nodes))
        
        print(f"Graph built with {self.num_nodes} nodes and {len(edges)} edges.")
        return self.adjacency_matrix
    
    def compute_laplacian(self):
        """
        Compute the graph Laplacian: L = D - W
        
        Returns:
            Graph Laplacian matrix
        """
        if self.adjacency_matrix is None:
            self.build_graph()
        
        print("Computing graph Laplacian...")
        
        # Compute degree matrix
        degrees = np.array(self.adjacency_matrix.sum(axis=1)).flatten()
        degree_matrix = diags(degrees, format='csr')
        
        # Laplacian: L = D - W
        self.laplacian_matrix = degree_matrix - self.adjacency_matrix
        
        print("Laplacian computed.")
        return self.laplacian_matrix
    
    def spectral_decomposition(self, k=100):
        """
        Perform eigendecomposition of the Laplacian.
        
        Args:
            k: Number of smallest eigenvalues/eigenvectors to compute
            
        Returns:
            Tuple of (eigenvalues, eigenvectors)
        """
        if self.laplacian_matrix is None:
            self.compute_laplacian()
        
        print(f"Computing spectral decomposition (k={k} eigenpairs)...")
        
        # Compute k smallest eigenvalues and eigenvectors
        # Note: eigsh returns eigenvalues in ascending order
        k = min(k, self.num_nodes - 2)  # Safety check
        
        try:
            eigenvalues, eigenvectors = eigsh(
                self.laplacian_matrix,
                k=k,
                which='SM',  # Smallest magnitude
                maxiter=1000
            )
            
            self.eigenvalues = eigenvalues
            self.eigenvectors = eigenvectors
            
            print(f"Spectral decomposition complete. Eigenvalue range: [{eigenvalues[0]:.6f}, {eigenvalues[-1]:.6f}]")
            
        except Exception as e:
            print(f"Warning: Spectral decomposition failed with error: {e}")
            print("Using fallback: identity transform")
            self.eigenvalues = np.arange(k)
            self.eigenvectors = np.eye(self.num_nodes, k)
        
        return self.eigenvalues, self.eigenvectors
    
    def get_spectral_coefficients(self):
        """
        Project image data onto spectral basis.
        
        Returns:
            Spectral coefficients
        """
        if self.eigenvectors is None:
            self.spectral_decomposition()
        
        # Flatten image to node signal
        signal = self.image.reshape(-1)
        
        # Project onto eigenvectors: coefficients = V^T * signal
        coefficients = self.eigenvectors.T @ signal
        
        return coefficients
    
    def reconstruct_from_spectral(self, coefficients):
        """
        Reconstruct image from spectral coefficients.
        
        Args:
            coefficients: Spectral coefficients
            
        Returns:
            Reconstructed image
        """
        if self.eigenvectors is None:
            raise ValueError("Spectral decomposition not computed yet")
        
        # Reconstruct signal: signal = V * coefficients
        signal = self.eigenvectors @ coefficients
        
        # Reshape to image
        reconstructed = signal.reshape(self.height, self.width, self.channels)
        
        return reconstructed
    
    def analyze_spectral_energy(self):
        """
        Analyze energy distribution across spectral bands.
        
        Returns:
            Dictionary with energy analysis
        """
        coefficients = self.get_spectral_coefficients()
        
        energy = np.abs(coefficients) ** 2
        total_energy = np.sum(energy)
        normalized_energy = energy / total_energy if total_energy > 0 else energy
        
        cumulative_energy = np.cumsum(normalized_energy)
        
        analysis = {
            'coefficients': coefficients,
            'energy': energy,
            'normalized_energy': normalized_energy,
            'cumulative_energy': cumulative_energy,
            'total_energy': total_energy,
            'eigenvalues': self.eigenvalues
        }
        
        return analysis
    
    def get_embedding_bands(self, min_freq_ratio=0.2, max_freq_ratio=0.8):
        """
        Identify suitable frequency bands for embedding.
        
        Mid-frequency bands are preferred as:
        - Low frequencies: Perceptually important (avoid)
        - High frequencies: Prone to compression/noise (avoid)
        - Mid frequencies: Balance between robustness and imperceptibility
        
        Args:
            min_freq_ratio: Minimum frequency ratio (0 to 1)
            max_freq_ratio: Maximum frequency ratio (0 to 1)
            
        Returns:
            Array of indices for embedding bands
        """
        if self.eigenvalues is None:
            self.spectral_decomposition()
        
        num_bands = len(self.eigenvalues)
        min_idx = int(num_bands * min_freq_ratio)
        max_idx = int(num_bands * max_freq_ratio)
        
        embedding_bands = np.arange(min_idx, max_idx)
        
        print(f"Selected embedding bands: {min_idx} to {max_idx} (out of {num_bands})")
        
        return embedding_bands


def create_simplified_graph(image, block_size=4):
    """
    Create a simplified CCDG for faster processing.
    
    Instead of per-pixel nodes, use block-based representation.
    
    Args:
        image: Input image
        block_size: Size of image blocks
        
    Returns:
        CCDGGraph instance
    """
    h, w, c = image.shape
    
    # Downsample image to blocks
    new_h = h // block_size
    new_w = w // block_size
    
    downsampled = np.zeros((new_h, new_w, c))
    
    for i in range(new_h):
        for j in range(new_w):
            block = image[i*block_size:(i+1)*block_size, 
                         j*block_size:(j+1)*block_size, :]
            downsampled[i, j, :] = np.mean(block, axis=(0, 1))
    
    return CCDGGraph(downsampled)
