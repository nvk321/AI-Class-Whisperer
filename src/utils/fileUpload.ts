import { v4 as uuidv4 } from 'uuid';
import { Storage } from '@google-cloud/storage';
import fs from 'fs';
import path from 'path';

export const ALLOWED_FILE_TYPES = ['image/jpeg', 'image/png', 'image/webp', 'application/pdf'];

const BUCKET_NAME = process.env.GOOGLE_CLOUD_BUCKET;
const storage = new Storage({
  keyFilename: process.env.GOOGLE_APPLICATION_CREDENTIALS,
});

export interface FileUploadResult {
  success: boolean;
  fileId?: string;
  filePath?: string;
  publicUrl?: string;
  error?: string;
}

export async function saveUploadedFile(file: File): Promise<FileUploadResult> {
  try {
    if (!ALLOWED_FILE_TYPES.includes(file.type)) {
      return {
        success: false,
        error: 'File type not supported',
      };
    }

    const bytes = await file.arrayBuffer();
    const buffer = Buffer.from(bytes);
    const fileId = uuidv4();
    const fileExtension = file.name.split('.').pop();
    const fileName = `${fileId}.${fileExtension}`;

    if (!BUCKET_NAME) {
      return { success: false, error: 'Google Cloud bucket not configured' };
    }

    const bucket = storage.bucket(BUCKET_NAME);
    const gcsFile = bucket.file(fileName);
    await gcsFile.save(buffer, { resumable: false, contentType: file.type });
    // Uniform bucket-level access may be enabled. Instead of changing ACLs,
    // create a signed URL that grants temporary read access to the uploaded object.
    const [signedUrl] = await gcsFile.getSignedUrl({
      action: 'read',
      expires: Date.now() + 60 * 60 * 1000, // 1 hour
    });
    const publicUrl = signedUrl;

    // Also save a local copy under public/uploads so the app can serve it directly
    try {
      const uploadsDir = path.join(process.cwd(), 'public', 'uploads');
      if (!fs.existsSync(uploadsDir)) fs.mkdirSync(uploadsDir, { recursive: true });
      const localPath = path.join(uploadsDir, fileName);
      fs.writeFileSync(localPath, buffer);
      const localUrl = `/uploads/${fileName}`;

      return {
        success: true,
        fileId,
        filePath: fileName,
        publicUrl,
        // local copies
        // @ts-ignore - allow extra props on return
        localUrl,
        // @ts-ignore
        localPath,
      } as unknown as FileUploadResult;
    } catch (localErr) {
      console.warn('Failed to save local copy of upload', localErr);
      return {
        success: true,
        fileId,
        filePath: fileName,
        publicUrl,
      };
    }
  } catch (error) {
    console.error('Error saving file to GCS:', error);
    return {
      success: false,
      error: 'Failed to save file to cloud storage',
    };
  }
}