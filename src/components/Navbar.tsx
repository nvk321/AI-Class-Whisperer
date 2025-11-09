import Link from 'next/link';

export default function Navbar() {
  return (
    <nav className="bg-white shadow-md">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-16">
          <div className="flex">
            <Link href="/" className="flex items-center">
              <span className="text-xl font-bold text-primary">AI Class Whisperer</span>
            </Link>
          </div>
          <div className="flex space-x-8">
            <Link href="/upload" className="inline-flex items-center px-1 pt-1 text-sm font-medium text-gray-700 hover:text-primary">
              Upload Notes
            </Link>
            <Link href="/library" className="inline-flex items-center px-1 pt-1 text-sm font-medium text-gray-700 hover:text-primary">
              Library
            </Link>
            <Link href="/tutor" className="inline-flex items-center px-1 pt-1 text-sm font-medium text-gray-700 hover:text-primary">
              Tutor
            </Link>
            <Link href="/about" className="inline-flex items-center px-1 pt-1 text-sm font-medium text-gray-700 hover:text-primary">
              About
            </Link>
          </div>
        </div>
      </div>
    </nav>
  );
}