import { useEffect, useState } from 'react';
import { Search } from 'lucide-react';
import type { Filters } from '../types';

interface FilterBarProps {
  filters: Filters;
  onChange: (filters: Filters) => void;
}

export default function FilterBar({ filters, onChange }: FilterBarProps) {
  const [query, setQuery] = useState(filters.q ?? '');

  useEffect(() => {
    setQuery(filters.q ?? '');
  }, [filters.q]);

  const handleSubmit: React.FormEventHandler<HTMLFormElement> = (event) => {
    event.preventDefault();
    onChange({
      ...filters,
      q: query.trim() || undefined,
    });
  };

  return (
    <div className="p-4 bg-white rounded-lg shadow-sm">
      <form onSubmit={handleSubmit} className="relative">
        <input
          className="w-full border border-gray-300 rounded-lg pl-10 pr-4 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
          placeholder="Search title, abstract or authors..."
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <Search className="absolute left-3 top-2.5 text-gray-400" size={18} />
        <button type="submit" className="sr-only">Search</button>
      </form>
    </div>
  );
}