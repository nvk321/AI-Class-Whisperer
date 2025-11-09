import { ImageAnnotatorClient } from '@google-cloud/vision';

const visionClient = new ImageAnnotatorClient();

export async function extractTextFromImage(imageBuffer: Buffer): Promise<string> {
  try {
    const [result] = await visionClient.textDetection(imageBuffer);
    const detections = result.textAnnotations;
    if (detections && detections.length > 0) {
      return detections[0].description || '';
    }
    return '';
  } catch (error) {
    console.error('Error in OCR processing:', error);
    throw new Error('Failed to process image');
  }
}

// Offline fallback using Tesseract.js
export async function extractTextOffline(imageBuffer: Buffer): Promise<string> {
  try {
    const { performOfflineOCR } = await import('@/utils/offlineOcr');
    return await performOfflineOCR(imageBuffer);
  } catch (error) {
    console.error('Error in offline OCR processing:', error);
    throw error;
  }
}