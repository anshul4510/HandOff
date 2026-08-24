import React from 'react';
import Link from 'next/link';

export function Sidebar() {
  return (
    <div className="w-64 bg-gray-900 text-white flex flex-col min-h-screen">
      <div className="p-6">
        <h1 className="text-2xl font-bold">Handoff</h1>
        <p className="text-xs text-gray-400 mt-1">Process Intelligence</p>
      </div>
      <nav className="flex-1 px-4 space-y-2">
        <Link href="/" className="block px-4 py-2 rounded-lg hover:bg-gray-800 text-gray-300 hover:text-white transition-colors">
          Dashboard
        </Link>
        <Link href="/issues" className="block px-4 py-2 rounded-lg hover:bg-gray-800 text-gray-300 hover:text-white transition-colors">
          Issues
        </Link>
        <div className="pt-6 pb-2">
          <p className="px-4 text-xs font-semibold text-gray-500 uppercase tracking-wider">Analytics</p>
        </div>
        <Link href="/analytics/workflows" className="block px-4 py-2 rounded-lg hover:bg-gray-800 text-gray-300 hover:text-white transition-colors">
          Workflows
        </Link>
        <Link href="/analytics/bottlenecks" className="block px-4 py-2 rounded-lg hover:bg-gray-800 text-gray-300 hover:text-white transition-colors">
          Bottlenecks
        </Link>
        <Link href="/analytics/models" className="block px-4 py-2 rounded-lg hover:bg-gray-800 text-gray-300 hover:text-white transition-colors">
          Models
        </Link>
      </nav>
    </div>
  );
}
