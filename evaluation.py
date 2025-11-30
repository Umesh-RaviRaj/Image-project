"""
Evaluation and Robustness Testing Module

This module implements:
- Quality metrics (PSNR, SSIM, BER)
- Robustness attacks (JPEG, noise, filtering, resizing)
- Comparative evaluation framework
"""

import numpy as np
from PIL import Image
import io
import utils
from scipy.ndimage import median_filter, gaussian_filter


class QualityMetrics:
    """
    Compute quality metrics for steganography evaluation.
    """
    
    @staticmethod
    def evaluate(cover_image, stego_image, original_message, extracted_message):
        """
        Compute comprehensive quality metrics.
        
        Args:
            cover_image: Original cover image
            stego_image: Stego image
            original_message: Original embedded message
            extracted_message: Extracted message
            
        Returns:
            Dictionary of metrics
        """
        # PSNR
        psnr = utils.calculate_psnr(cover_image, stego_image)
        
        # SSIM
        ssim = utils.calculate_ssim(cover_image, stego_image)
        
        # BER
        original_bits = utils.text_to_bits(original_message)
        extracted_bits = utils.text_to_bits(extracted_message)
        ber = utils.calculate_ber(original_bits, extracted_bits)
        
        # Message accuracy
        message_correct = (original_message == extracted_message)
        
        # MSE
        mse = np.mean((cover_image.astype(float) - stego_image.astype(float)) ** 2)
        
        metrics = {
            'PSNR': psnr,
            'SSIM': ssim,
            'BER': ber,
            'MSE': mse,
            'Message_Correct': message_correct,
            'Message_Length': len(original_message),
            'Extraction_Length': len(extracted_message)
        }
        
        return metrics
    
    @staticmethod
    def print_metrics(metrics, method_name=""):
        """
        Print metrics in a formatted way.
        
        Args:
            metrics: Dictionary of metrics
            method_name: Name of the method
        """
        print("\n" + "="*60)
        if method_name:
            print(f"Evaluation Metrics - {method_name}")
        else:
            print("Evaluation Metrics")
        print("="*60)
        print(f"PSNR:              {metrics['PSNR']:.2f} dB")
        print(f"SSIM:              {metrics['SSIM']:.4f}")
        print(f"MSE:               {metrics['MSE']:.4f}")
        print(f"BER:               {metrics['BER']:.4f}")
        print(f"Message Correct:   {metrics['Message_Correct']}")
        print(f"Original Length:   {metrics['Message_Length']} chars")
        print(f"Extracted Length:  {metrics['Extraction_Length']} chars")
        print("="*60 + "\n")


class RobustnessAttacks:
    """
    Apply various attacks to test robustness.
    """
    
    @staticmethod
    def jpeg_compression(image, quality=75):
        """
        Apply JPEG compression.
        
        Args:
            image: Input image
            quality: JPEG quality (0-100)
            
        Returns:
            Compressed image
        """
        # Convert to PIL Image
        pil_image = Image.fromarray(image.astype(np.uint8))
        
        # Save to bytes buffer with JPEG compression
        buffer = io.BytesIO()
        pil_image.save(buffer, format='JPEG', quality=quality)
        buffer.seek(0)
        
        # Load back
        compressed_image = Image.open(buffer)
        
        return np.array(compressed_image)
    
    @staticmethod
    def gaussian_noise(image, sigma=5):
        """
        Add Gaussian noise.
        
        Args:
            image: Input image
            sigma: Standard deviation of noise
            
        Returns:
            Noisy image
        """
        noise = np.random.normal(0, sigma, image.shape)
        noisy_image = image.astype(float) + noise
        noisy_image = np.clip(noisy_image, 0, 255)
        
        return noisy_image.astype(np.uint8)
    
    @staticmethod
    def median_filtering(image, size=3):
        """
        Apply median filter.
        
        Args:
            image: Input image
            size: Filter size
            
        Returns:
            Filtered image
        """
        filtered = np.zeros_like(image)
        
        for c in range(image.shape[2]):
            filtered[:, :, c] = median_filter(image[:, :, c], size=size)
        
        return filtered.astype(np.uint8)
    
    @staticmethod
    def gaussian_blur(image, sigma=1.0):
        """
        Apply Gaussian blur.
        
        Args:
            image: Input image
            sigma: Standard deviation for Gaussian kernel
            
        Returns:
            Blurred image
        """
        blurred = np.zeros_like(image, dtype=float)
        
        for c in range(image.shape[2]):
            blurred[:, :, c] = gaussian_filter(image[:, :, c].astype(float), sigma=sigma)
        
        return np.clip(blurred, 0, 255).astype(np.uint8)
    
    @staticmethod
    def resize_attack(image, scale=0.75):
        """
        Resize image (downscale then upscale).
        
        Args:
            image: Input image
            scale: Scale factor
            
        Returns:
            Resized image
        """
        pil_image = Image.fromarray(image.astype(np.uint8))
        
        # Downscale
        new_size = (int(pil_image.width * scale), int(pil_image.height * scale))
        downscaled = pil_image.resize(new_size, Image.LANCZOS)
        
        # Upscale back to original size
        upscaled = downscaled.resize((pil_image.width, pil_image.height), Image.LANCZOS)
        
        return np.array(upscaled)
    
    @staticmethod
    def rotation_attack(image, angle=5):
        """
        Rotate image slightly.
        
        Args:
            image: Input image
            angle: Rotation angle in degrees
            
        Returns:
            Rotated image
        """
        pil_image = Image.fromarray(image.astype(np.uint8))
        rotated = pil_image.rotate(angle, fillcolor=(128, 128, 128))
        
        return np.array(rotated)
    
    @staticmethod
    def crop_attack(image, crop_ratio=0.9):
        """
        Crop image and pad back to original size.
        
        Args:
            image: Input image
            crop_ratio: Ratio of image to keep
            
        Returns:
            Cropped and padded image
        """
        h, w = image.shape[:2]
        new_h = int(h * crop_ratio)
        new_w = int(w * crop_ratio)
        
        # Center crop
        start_y = (h - new_h) // 2
        start_x = (w - new_w) // 2
        
        cropped = image[start_y:start_y+new_h, start_x:start_x+new_w]
        
        # Pad back
        pil_cropped = Image.fromarray(cropped.astype(np.uint8))
        result = Image.new('RGB', (w, h), (128, 128, 128))
        result.paste(pil_cropped, (start_x, start_y))
        
        return np.array(result)


class RobustnessEvaluator:
    """
    Evaluate robustness of steganography methods against attacks.
    """
    
    def __init__(self):
        self.attacks = {
            'JPEG_90': lambda img: RobustnessAttacks.jpeg_compression(img, quality=90),
            'JPEG_75': lambda img: RobustnessAttacks.jpeg_compression(img, quality=75),
            'JPEG_50': lambda img: RobustnessAttacks.jpeg_compression(img, quality=50),
            'Gaussian_Noise_5': lambda img: RobustnessAttacks.gaussian_noise(img, sigma=5),
            'Gaussian_Noise_10': lambda img: RobustnessAttacks.gaussian_noise(img, sigma=10),
            'Median_Filter_3': lambda img: RobustnessAttacks.median_filtering(img, size=3),
            'Median_Filter_5': lambda img: RobustnessAttacks.median_filtering(img, size=5),
            'Gaussian_Blur_1': lambda img: RobustnessAttacks.gaussian_blur(img, sigma=1.0),
            'Gaussian_Blur_2': lambda img: RobustnessAttacks.gaussian_blur(img, sigma=2.0),
            'Resize_0.75': lambda img: RobustnessAttacks.resize_attack(img, scale=0.75),
            'Resize_0.5': lambda img: RobustnessAttacks.resize_attack(img, scale=0.5),
        }
    
    def evaluate_robustness(self, stego_image, extractor, reference_image, original_message):
        """
        Evaluate robustness against all attacks.
        
        Args:
            stego_image: Stego image
            extractor: Extraction function or object
            reference_image: Reference cover image
            original_message: Original embedded message
            
        Returns:
            Dictionary of results for each attack
        """
        results = {}
        original_bits = utils.text_to_bits(original_message)
        
        print("\nEvaluating robustness against attacks...")
        print("="*60)
        
        for attack_name, attack_func in self.attacks.items():
            try:
                # Apply attack
                attacked_image = attack_func(stego_image)
                
                # Extract message
                if hasattr(extractor, 'extract_message'):
                    # Object with extract_message method
                    extractor.stego_image = attacked_image
                    extracted_message = extractor.extract_message(reference_image)
                else:
                    # Function
                    extracted_message = extractor(attacked_image, reference_image)
                
                # Calculate metrics
                extracted_bits = utils.text_to_bits(extracted_message)
                ber = utils.calculate_ber(original_bits, extracted_bits)
                psnr = utils.calculate_psnr(stego_image, attacked_image)
                message_correct = (original_message == extracted_message)
                
                results[attack_name] = {
                    'BER': ber,
                    'PSNR': psnr,
                    'Message_Correct': message_correct,
                    'Extracted_Message': extracted_message
                }
                
                status = "✓" if message_correct else "✗"
                print(f"{status} {attack_name:20s} - BER: {ber:.4f}, PSNR: {psnr:.2f} dB")
                
            except Exception as e:
                print(f"✗ {attack_name:20s} - Error: {str(e)}")
                results[attack_name] = {
                    'BER': 1.0,
                    'PSNR': 0.0,
                    'Message_Correct': False,
                    'Error': str(e)
                }
        
        print("="*60 + "\n")
        
        return results
    
    def summarize_robustness(self, results):
        """
        Summarize robustness results.
        
        Args:
            results: Dictionary of attack results
            
        Returns:
            Summary statistics
        """
        total_attacks = len(results)
        successful_extractions = sum(1 for r in results.values() if r.get('Message_Correct', False))
        average_ber = np.mean([r.get('BER', 1.0) for r in results.values()])
        
        summary = {
            'Total_Attacks': total_attacks,
            'Successful_Extractions': successful_extractions,
            'Success_Rate': successful_extractions / total_attacks if total_attacks > 0 else 0,
            'Average_BER': average_ber
        }
        
        return summary


class ComparativeEvaluator:
    """
    Compare multiple steganography methods.
    """
    
    def __init__(self):
        self.results = {}
    
    def add_result(self, method_name, metrics, robustness_results=None):
        """
        Add results for a method.
        
        Args:
            method_name: Name of the method
            metrics: Quality metrics
            robustness_results: Optional robustness results
        """
        self.results[method_name] = {
            'metrics': metrics,
            'robustness': robustness_results
        }
    
    def print_comparison(self):
        """
        Print comparative results.
        """
        print("\n" + "="*80)
        print("COMPARATIVE EVALUATION")
        print("="*80)
        
        # Quality metrics comparison
        print("\nQuality Metrics:")
        print("-" * 80)
        print(f"{'Method':<20} {'PSNR (dB)':<12} {'SSIM':<10} {'BER':<10} {'Correct':<10}")
        print("-" * 80)
        
        for method_name, data in self.results.items():
            metrics = data['metrics']
            print(f"{method_name:<20} {metrics['PSNR']:>10.2f}  "
                  f"{metrics['SSIM']:>8.4f}  {metrics['BER']:>8.4f}  "
                  f"{'Yes' if metrics['Message_Correct'] else 'No':<10}")
        
        print("-" * 80)
        
        # Robustness comparison
        if any(data.get('robustness') is not None for data in self.results.values()):
            print("\nRobustness Comparison:")
            print("-" * 80)
            
            robustness_eval = RobustnessEvaluator()
            
            for method_name, data in self.results.items():
                if data.get('robustness'):
                    summary = robustness_eval.summarize_robustness(data['robustness'])
                    print(f"\n{method_name}:")
                    print(f"  Success Rate: {summary['Success_Rate']*100:.1f}% "
                          f"({summary['Successful_Extractions']}/{summary['Total_Attacks']})")
                    print(f"  Average BER:  {summary['Average_BER']:.4f}")
        
        print("="*80 + "\n")
    
    def get_best_method(self, metric='PSNR'):
        """
        Determine the best method based on a metric.
        
        Args:
            metric: Metric to compare ('PSNR', 'SSIM', 'BER')
            
        Returns:
            Name of best method
        """
        if metric == 'BER':
            # Lower is better
            best_method = min(self.results.items(), 
                            key=lambda x: x[1]['metrics'].get(metric, float('inf')))
        else:
            # Higher is better
            best_method = max(self.results.items(), 
                            key=lambda x: x[1]['metrics'].get(metric, 0))
        
        return best_method[0]
