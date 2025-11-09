interface ProcessingStatusProps {
  status: 'idle' | 'processing' | 'complete' | 'error';
  text?: string;
  error?: string;
}

export default function ProcessingStatus({ status, text, error }: ProcessingStatusProps) {
  const statusMessages = {
    idle: 'Ready to process',
    processing: 'Processing your document...',
    complete: 'Processing complete',
    error: 'An error occurred'
  };

  const statusColors = {
    idle: 'bg-gray-100 text-gray-600',
    processing: 'bg-blue-100 text-blue-600',
    complete: 'bg-green-100 text-green-600',
    error: 'bg-red-100 text-red-600'
  };

  return (
    <div className="w-full space-y-4">
      <div className={`p-4 rounded-lg ${statusColors[status]}`}>
        <p className="font-medium">{statusMessages[status]}</p>
        {status === 'error' && error && (
          <p className="mt-2 text-sm text-red-500">{error}</p>
        )}
      </div>
      
      {status === 'complete' && text && (
        <div className="p-6 bg-white rounded-lg shadow-sm border">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Extracted Text</h3>
          <div className="prose prose-sm max-w-none">
            <p className="whitespace-pre-wrap">{text}</p>
          </div>
        </div>
      )}
    </div>
  );
}