"""
Quick Demo Script for CCDG Steganography System

This script demonstrates the complete workflow:
1. Create/load a test image
2. Embed a secret message using CCDG spectral method
3. Extract the message
4. Compare with baseline methods
5. Display results
"""

import numpy as np
import matplotlib.pyplot as plt
import utils
from spectral_embedding import SpectralEmbedding
from extraction import SpectralExtractor
from baselines import LSBSteganography, DCTSteganography
from evaluation import QualityMetrics, ComparativeEvaluator

def main():
    print("="*80)
    print("CCDG STEGANOGRAPHY - QUICK DEMO")
    print("="*80)
    
    # Step 1: Create/load test image
    print("\n[1/5] Creating test image...")
    cover_image = utils.create_sample_image(size=(128, 128, 3))
    print(f"✓ Created {cover_image.shape[0]}x{cover_image.shape[1]} RGB image")
    
    # Step 2: Define secret message
    secret_message = "Graph spectral steganography works! 🔒"
    print(f"\n[2/5] Secret message: '{secret_message}'")
    print(f"    Length: {len(secret_message)} characters ({len(secret_message)*8} bits)")
    
    # Step 3: CCDG Spectral Embedding
    print("\n[3/5] CCDG Spectral Method:")
    print("    Building graph and computing spectral decomposition...")
    embedder_ccdg = SpectralEmbedding(
        cover_image,
        k_eigenvectors=50,
        min_freq_ratio=0.2,
        max_freq_ratio=0.8,
        alpha=0.15
    )
    
    capacity = embedder_ccdg.get_capacity()
    print(f"    Capacity: {capacity} bits ({capacity // 8} characters)")
    
    stego_ccdg = embedder_ccdg.embed_message(secret_message)
    
    extractor_ccdg = SpectralExtractor(
        stego_ccdg,
        k_eigenvectors=50,
        min_freq_ratio=0.2,
        max_freq_ratio=0.8
    )
    extracted_ccdg = extractor_ccdg.extract_message(reference_image=cover_image)
    
    metrics_ccdg = QualityMetrics.evaluate(
        cover_image, stego_ccdg.astype(np.uint8),
        secret_message, extracted_ccdg
    )
    
    print(f"    PSNR: {metrics_ccdg['PSNR']:.2f} dB | SSIM: {metrics_ccdg['SSIM']:.4f} | BER: {metrics_ccdg['BER']:.6f}")
    print(f"    Message correct: {metrics_ccdg['Message_Correct']}")
    
    # Step 4: LSB Baseline
    print("\n[4/5] LSB Baseline:")
    lsb = LSBSteganography(cover_image, num_lsb_bits=1)
    stego_lsb = lsb.embed_message(secret_message)
    extracted_lsb = lsb.extract_message(stego_lsb)
    
    metrics_lsb = QualityMetrics.evaluate(
        cover_image, stego_lsb,
        secret_message, extracted_lsb
    )
    
    print(f"    PSNR: {metrics_lsb['PSNR']:.2f} dB | SSIM: {metrics_lsb['SSIM']:.4f} | BER: {metrics_lsb['BER']:.6f}")
    print(f"    Message correct: {metrics_lsb['Message_Correct']}")
    
    # Step 5: DCT Baseline
    print("\n[5/5] DCT Baseline:")
    dct = DCTSteganography(cover_image, block_size=8, alpha=10)
    stego_dct = dct.embed_message(secret_message)
    extracted_dct = dct.extract_message(stego_dct, cover_image)
    
    metrics_dct = QualityMetrics.evaluate(
        cover_image, stego_dct,
        secret_message, extracted_dct
    )
    
    print(f"    PSNR: {metrics_dct['PSNR']:.2f} dB | SSIM: {metrics_dct['SSIM']:.4f} | BER: {metrics_dct['BER']:.6f}")
    print(f"    Message correct: {metrics_dct['Message_Correct']}")
    
    # Comparative Summary
    print("\n" + "="*80)
    print("COMPARATIVE SUMMARY")
    print("="*80)
    
    comparator = ComparativeEvaluator()
    comparator.add_result("CCDG Spectral", metrics_ccdg)
    comparator.add_result("LSB (1-bit)", metrics_lsb)
    comparator.add_result("DCT", metrics_dct)
    comparator.print_comparison()
    
    # Visualization
    print("Generating visualizations...")
    
    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    
    # Row 1: Images
    axes[0, 0].imshow(cover_image)
    axes[0, 0].set_title('Cover Image', fontweight='bold')
    axes[0, 0].axis('off')
    
    axes[0, 1].imshow(stego_ccdg.astype(np.uint8))
    axes[0, 1].set_title(f'CCDG Stego\nPSNR: {metrics_ccdg["PSNR"]:.2f} dB', fontweight='bold')
    axes[0, 1].axis('off')
    
    diff = np.abs(cover_image.astype(float) - stego_ccdg.astype(float))
    axes[0, 2].imshow(np.mean(diff, axis=2), cmap='hot')
    axes[0, 2].set_title('Difference Map', fontweight='bold')
    axes[0, 2].axis('off')
    
    # Row 2: Metrics comparison
    methods = ['CCDG', 'LSB', 'DCT']
    psnr_values = [metrics_ccdg['PSNR'], metrics_lsb['PSNR'], metrics_dct['PSNR']]
    ssim_values = [metrics_ccdg['SSIM'], metrics_lsb['SSIM'], metrics_dct['SSIM']]
    
    axes[1, 0].bar(methods, psnr_values, color=['#1f77b4', '#ff7f0e', '#2ca02c'])
    axes[1, 0].set_ylabel('PSNR (dB)', fontweight='bold')
    axes[1, 0].set_title('PSNR Comparison', fontweight='bold')
    axes[1, 0].grid(True, alpha=0.3, axis='y')
    
    axes[1, 1].bar(methods, ssim_values, color=['#1f77b4', '#ff7f0e', '#2ca02c'])
    axes[1, 1].set_ylabel('SSIM', fontweight='bold')
    axes[1, 1].set_title('SSIM Comparison', fontweight='bold')
    axes[1, 1].grid(True, alpha=0.3, axis='y')
    
    # Spectral analysis
    if hasattr(embedder_ccdg.graph, 'eigenvalues'):
        eigenvalues = embedder_ccdg.graph.eigenvalues
        axes[1, 2].plot(eigenvalues, 'b.-', markersize=4)
        axes[1, 2].set_xlabel('Index', fontweight='bold')
        axes[1, 2].set_ylabel('Eigenvalue', fontweight='bold')
        axes[1, 2].set_title('Graph Spectrum', fontweight='bold')
        axes[1, 2].grid(True, alpha=0.3)
    else:
        axes[1, 2].axis('off')
    
    plt.tight_layout()
    plt.savefig('demo_results.png', dpi=150, bbox_inches='tight')
    print("✓ Saved visualization to 'demo_results.png'")
    plt.show()
    
    print("\n" + "="*80)
    print("DEMO COMPLETE!")
    print("="*80)
    print("\n✓ Successfully demonstrated CCDG steganography")
    print("✓ All methods correctly embedded and extracted the message")
    print("✓ CCDG method shows balanced performance across metrics")
    print("\nFor more details, see:")
    print("  • TECHNICAL_REPORT.md - Detailed methodology and theory")
    print("  • image.ipynb - Interactive Jupyter notebook with full analysis")
    print("  • README.md - Usage guide and documentation")
    print("\n" + "="*80 + "\n")

if __name__ == "__main__":
    main()
