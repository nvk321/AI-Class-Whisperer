import { createWorker } from 'tesseract.js';
import sharp from 'sharp';

export async function processImageForOfflineOCR(imageBuffer: Buffer): Promise<Buffer> {
  // Preprocess image for better OCR results
  return await sharp(imageBuffer)
    .grayscale() // Convert to grayscale
    .normalize() // Normalize the image
    .sharpen() // Sharpen the image
    .toBuffer();
}

export async function performOfflineOCR(imageBuffer: Buffer): Promise<string> {
  const worker = await createWorker();
  
  try {
    // Process image for better OCR results
    const processedImage = await processImageForOfflineOCR(imageBuffer);

    await worker.loadLanguage('eng');
    await worker.initialize('eng');
    
    const { data: { text } } = await worker.recognize(processedImage);
    
    await worker.terminate();
    
    return text;
  } catch (error) {
    await worker.terminate();
    throw error;
  }
}