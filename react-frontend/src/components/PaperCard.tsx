import { FileText, ExternalLink } from 'lucide-react';
import type { Paper } from '../types';

interface PaperCardProps {
  paper: Paper;
}

export default function PaperCard({ paper }: PaperCardProps) {
  const hasPdf = Boolean(paper.pdf);

  return (
    <div className="bg-white shadow-sm rounded-lg p-5 hover:shadow-md transition-shadow border border-gray-100">
      <div className="flex items-start justify-between gap-3">
        <h2 className="text-lg font-semibold text-gray-900 flex-1">
          {paper.title}
        </h2>
        <a
          href={hasPdf ? paper.pdf : undefined}
          target={hasPdf ? "_blank" : undefined}
          rel={hasPdf ? "noopener noreferrer" : undefined}
          className="flex-shrink-0"
          title={hasPdf ? "Download PDF" : "PDF unavailable"}
          aria-disabled={!hasPdf}
          tabIndex={hasPdf ? 0 : -1}
          onClick={!hasPdf ? (event) => event.preventDefault() : undefined}
        >
          <FileText
            className={hasPdf ? "text-red-500 hover:text-red-600 cursor-pointer" : "text-gray-300 cursor-not-allowed"}
            size={20}
          />
        </a>
      </div>

      <p className="text-sm text-gray-600 mt-2">{paper.authors}</p>

      <div className="flex items-center gap-2 mt-1">
        <span className="text-xs px-2 py-1 bg-blue-100 text-blue-700 rounded">
          {paper.venue}
        </span>
        <span className="text-xs text-gray-500">
          {paper.year}
        </span>
      </div>

      <p className="text-gray-700 text-sm mt-3 line-clamp-3">
        {paper.abstract}
      </p>

      <div className="flex gap-4 mt-4">
        <a
          href={hasPdf ? paper.pdf : undefined}
          target={hasPdf ? "_blank" : undefined}
          rel={hasPdf ? "noopener noreferrer" : undefined}
          className={`text-sm flex items-center gap-1 ${hasPdf ? "text-blue-600 hover:text-blue-700 hover:underline" : "text-gray-400 cursor-not-allowed"}`}
          aria-disabled={!hasPdf}
          tabIndex={hasPdf ? 0 : -1}
          onClick={!hasPdf ? (event) => event.preventDefault() : undefined}
        >
          <FileText size={14} /> PDF
        </a>
        <a
          href={paper.url}
          target="_blank"
          rel="noopener noreferrer"
          className="text-sm text-gray-600 hover:text-gray-800 hover:underline flex items-center gap-1"
        >
          <ExternalLink size={14} /> View Page
        </a>
      </div>
    </div>
  );
}