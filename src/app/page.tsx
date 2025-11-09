import Link from 'next/link'

export default function Home() {
  return (
    <main className="min-h-screen bg-gray-50">
      <div className="max-w-5xl mx-auto px-6 py-20">
        <div className="bg-white p-12 rounded-lg shadow">
          <h1 className="text-5xl font-extrabold text-center text-primary mb-4">AI Class Whisperer</h1>
          <p className="text-lg text-center text-gray-600 mb-8">Upload. Learn. Share. Smarter.</p>

          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <Link href="/upload" className="px-6 py-3 bg-primary text-white rounded-lg hover:bg-primary-dark text-center">
              Upload Notes
            </Link>
            <Link href="/library" className="px-6 py-3 bg-indigo-100 text-primary rounded-lg hover:bg-indigo-200 text-center">
              View Notes Library
            </Link>
            <Link href="/tutor" className="px-6 py-3 bg-secondary text-white rounded-lg hover:bg-secondary-dark text-center">
              Whisperer (Tutor)
            </Link>
          </div>
        </div>
      </div>
    </main>
  )
}