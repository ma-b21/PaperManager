import { useCallback, useState } from 'react';
import PaperList from './components/PaperList';
import SideFilter from './components/SideFilter';
import FilterBar from './components/FilterBar';
import type { Filters } from './types';
import { USE_MOCK } from './api';

const HEADER_HEIGHT = 64; // 固定 header 高度（h-16 = 64px）

function App() {
  const [filters, setFilters] = useState<Filters>({});
  const [venues, setVenues] = useState<string[]>([]);
  const [years, setYears] = useState<number[]>([]);

  const handleFacetsUpdate = useCallback((facets: { venues: string[]; years: number[] }) => {
    setVenues(facets.venues);
    setYears(facets.years);
  }, []);

  return (
    <div className="min-h-screen bg-gray-50">

      {/* Header 固定 */}
      <header className="bg-white shadow-sm fixed top-0 left-0 w-full z-30 h-16 flex items-center">
        <div className="max-w-7xl mx-auto px-4 w-full">
          <div className="flex items-center justify-between h-full">
            <div>
              <h1 className="text-2xl font-bold text-gray-900">
                Mapu's Paper Manager
              </h1>
              <p className="text-sm text-gray-500 mt-1">
                Academic paper collection and management
              </p>
            </div>
            {USE_MOCK && (
              <span className="px-3 py-1 bg-yellow-100 text-yellow-800 text-xs rounded-full">
                Mock Mode
              </span>
            )}
          </div>
        </div>
      </header>

      {/* 主体部分，从 header 下面开始，不会穿透 */}
      <main
        className="max-w-7xl mx-auto px-4 flex gap-6"
        style={{ paddingTop: HEADER_HEIGHT + 16 }} // 确保刚好贴住 header，下方无空隙
      >

        {/* 左侧 SideFilter，控制所有过滤 */}
        <div className="w-64">
          <div
            className="sticky"
            style={{ top: HEADER_HEIGHT + 16 }} // 与 main 的 paddingTop 对齐
          >
            <SideFilter
              venues={venues}
              years={years}
              filters={filters}
              onChange={setFilters}
            />
          </div>
        </div>

        {/* 右侧内容 */}
        <div className="flex-1">
          <div
            className="sticky z-20 bg-gray-50/95 backdrop-blur"
            style={{ top: HEADER_HEIGHT }}
          >
            <div className="py-3">
              <FilterBar filters={filters} onChange={setFilters} />
            </div>
          </div>

          {/* PaperList */}
          <div className="mt-6">
            <PaperList
              filters={filters}
              onFacetsUpdate={handleFacetsUpdate}
            />
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;
