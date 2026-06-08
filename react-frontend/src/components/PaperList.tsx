import { useState, useEffect, useRef } from 'react';
import { Loader2, ChevronsLeft, ChevronLeft, ChevronRight, ChevronsRight } from 'lucide-react';
import { fetchPapers } from '../api';
import type { Filters, PaperListResponse } from '../types';
import PaperCard from './PaperCard';

interface PaperListProps {
  filters: Filters;
  onFacetsUpdate: (facets: { venues: string[]; years: number[] }) => void;
}

const DEFAULT_PAGE_SIZE = 10;

const omitPage = (input: Filters): Filters => {
  const { page: _ignored, ...rest } = input;
  return rest;
};

export default function PaperList({ filters, onFacetsUpdate }: PaperListProps) {
  const [baseFilters, setBaseFilters] = useState<Filters>(() => omitPage(filters));
  const [page, setPage] = useState(1);
  const [response, setResponse] = useState<PaperListResponse | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const lastFacetKeywordRef = useRef<string | undefined>(undefined);
  const pageSize = baseFilters.pageSize ?? DEFAULT_PAGE_SIZE;

  useEffect(() => {
    setBaseFilters(omitPage(filters));
    setPage(1);
  }, [filters]);

  useEffect(() => {
    let cancelled = false;

    const loadPapers = async () => {
      setIsLoading(true);
      setError(null);
      setResponse(null);

      try {
        const data = await fetchPapers({
          ...baseFilters,
          page,
          pageSize,
        });
        if (cancelled) return;
        setResponse(data);

        if (page === 1) {
          const currentKeyword = (baseFilters.q ?? '').trim();
          if (lastFacetKeywordRef.current !== currentKeyword) {
            lastFacetKeywordRef.current = currentKeyword;
            onFacetsUpdate({
              venues: data.venues,
              years: data.years,
            });
          }
        }
      } catch (err) {
        if (cancelled) return;
        setError(err instanceof Error ? err.message : 'Failed to load papers');
        console.error('Error loading papers:', err);
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    };

    loadPapers();

    return () => {
      cancelled = true;
    };
  }, [baseFilters, page, pageSize, onFacetsUpdate]);

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center p-12">
        <Loader2 className="animate-spin text-blue-500 mb-2" size={32} />
        <p className="text-gray-500 text-sm">Loading papers...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="text-center p-12">
        <p className="text-red-500 text-lg">⚠️ Error: {error}</p>
        <p className="text-gray-400 text-sm mt-2">Please check your backend connection</p>
      </div>
    );
  }

  if (!response || response.items.length === 0) {
    return (
      <div className="text-center p-12">
        <p className="text-gray-500 text-lg">📚 No papers found</p>
        <p className="text-gray-400 text-sm mt-2">Try adjusting your filters</p>
      </div>
    );
  }

  const { items, page: currentPage, totalPages, total } = response;

  const canPrev = currentPage > 1;
  const canNext = totalPages > 0 && currentPage < totalPages;

  const gotoPage = (newPage: number) => {
    const safePage = Math.max(1, Math.min(newPage, Math.max(totalPages, 1)));
    if (safePage === currentPage) return;
    setPage(safePage);
  };

  return (
    <div className="space-y-6">
      <p className="text-sm text-gray-500">
        Found {total} paper{total !== 1 ? 's' : ''}
      </p>
      <div className="grid gap-4">
        {items.map((paper) => (
          <PaperCard key={paper.hash} paper={paper} />
        ))}
      </div>
      {totalPages > 1 && (
        <div className="flex items-center justify-between border-t border-gray-200 pt-4">
          <p className="text-xs text-gray-500">
            Page {currentPage} of {totalPages}
          </p>
          <div className="flex items-center gap-2">
            <button
              className="flex items-center gap-1 px-3 py-1.5 rounded-md border border-gray-200 text-sm disabled:opacity-50"
              onClick={() => gotoPage(1)}
              disabled={!canPrev}
            >
              <ChevronsLeft size={16} />
            </button>
            <button
              className="flex items-center gap-1 px-3 py-1.5 rounded-md border border-gray-200 text-sm disabled:opacity-50"
              onClick={() => gotoPage(currentPage - 1)}
              disabled={!canPrev}
            >
              <ChevronLeft size={16} />
              Prev
            </button>
            <button
              className="flex items-center gap-1 px-3 py-1.5 rounded-md border border-gray-200 text-sm disabled:opacity-50"
              onClick={() => gotoPage(currentPage + 1)}
              disabled={!canNext}
            >
              Next
              <ChevronRight size={16} />
            </button>
            <button
              className="flex items-center gap-1 px-3 py-1.5 rounded-md border border-gray-200 text-sm disabled:opacity-50"
              onClick={() => gotoPage(totalPages)}
              disabled={!canNext}
            >
              <ChevronsRight size={16} />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
