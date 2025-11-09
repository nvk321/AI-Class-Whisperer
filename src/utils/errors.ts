export class APIError extends Error {
  constructor(
    public message: string,
    public statusCode: number = 500,
    public data?: any
  ) {
    super(message);
    this.name = 'APIError';
  }
}

export function handleAPIError(error: unknown) {
  if (error instanceof APIError) {
    return {
      error: error.message,
      statusCode: error.statusCode,
      data: error.data,
    };
  }

  // Handle unknown errors
  console.error('Unexpected error:', error);
  return {
    error: 'An unexpected error occurred',
    statusCode: 500,
  };
}