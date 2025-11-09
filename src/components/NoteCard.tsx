import { DocumentTextIcon } from '@heroicons/react/24/outline';
import Image from 'next/image';

interface NoteCardProps {
  id: string;
  title: string;
  subject: string;
  thumbnailUrl?: string;
  uploadedBy: string;
  date: string;
  onSummarize: (id: string) => void;
  onDelete?: (id: string) => void;
  onClick?: (id: string) => void;
}

export default function NoteCard({
  id,
  title,
  subject,
  thumbnailUrl,
  uploadedBy,
  date,
  onSummarize,
  onDelete,
  onClick,
}: NoteCardProps) {
  return (
    <div onClick={() => onClick?.(id)} role={onClick ? 'button' : undefined} className={`bg-white rounded-lg shadow-sm border hover:shadow-md transition-shadow duration-200 ${onClick ? 'cursor-pointer' : ''}`}>
      <div className="aspect-w-16 aspect-h-9 relative rounded-t-lg overflow-hidden bg-gray-100">
        {thumbnailUrl ? (
          <Image
            src={thumbnailUrl}
            alt={title}
            fill
            className="object-cover"
          />
        ) : (
          <div className="flex items-center justify-center h-full bg-gray-50">
            <DocumentTextIcon className="w-12 h-12 text-gray-400" />
          </div>
        )}
      </div>
      
      <div className="p-4">
        <div className="mb-3">
          <span className="inline-block px-2 py-1 text-xs font-medium text-primary-dark bg-primary/10 rounded-full">
            {subject}
          </span>
        </div>
        
        <h3 className="text-lg font-medium text-gray-900 mb-2 line-clamp-2">
          {title}
        </h3>
        
        <div className="flex items-center justify-between text-sm text-gray-500 mb-4">
          <span>{uploadedBy}</span>
          <span>{date}</span>
        </div>
        
        <div className="flex gap-2">
          <button
            onClick={(e) => { e.stopPropagation(); onSummarize(id); }}
            className="flex-1 py-2 px-4 bg-secondary/10 text-secondary-dark hover:bg-secondary/20 
                     rounded-md transition-colors duration-200 text-sm font-medium"
          >
            Open
          </button>
          <button
            onClick={(e) => { e.stopPropagation(); onDelete?.(id); }}
            className="px-3 py-2 bg-red-100 text-red-700 rounded-md text-sm"
          >
            Delete
          </button>
        </div>
      </div>
    </div>
  );
}