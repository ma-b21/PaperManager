import { useMemo } from "react";
import type { Filters } from "../types";

interface SideFilterProps {
    venues: string[];
    years: number[];
    filters: Filters;
    onChange: (f: Filters) => void;
    maxShow?: number;              // 可选：每组标签最多显示多少条（默认为 200）
}

export default function SideFilter({ venues, years, filters, onChange, maxShow = 200 }: SideFilterProps) {
    const venuesSorted = useMemo(
        () => [...venues].sort((a, b) => a.localeCompare(b)).slice(0, maxShow),
        [venues, maxShow],
    );

    const yearsSorted = useMemo(
        () => [...years].sort((a, b) => b - a).slice(0, maxShow),
        [years, maxShow],
    );

    const isAllVenuesSelected = !filters.venues || filters.venues.length === 0;
    const isAllYearsSelected = !filters.years || filters.years.length === 0;

    const toggleVenue = (v: string) => {
        const list = filters.venues ? [...filters.venues] : [];
        const idx = list.indexOf(v);
        if (idx >= 0) list.splice(idx, 1);
        else list.push(v);
        onChange({
            ...filters,
            venues: list.length ? list : undefined,
        });
    };

    const toggleYear = (y: number) => {
        const list = filters.years ? [...filters.years] : [];
        const idx = list.indexOf(y);
        if (idx >= 0) list.splice(idx, 1);
        else list.push(y);
        onChange({
            ...filters,
            years: list.length ? list : undefined,
        });
    };

    const clearAll = () => onChange({ ...filters, years: undefined, venues: undefined });

    return (
        <aside className="w-64 sticky top-20 bg-white p-4 rounded-lg shadow-sm h-fit">
            <div className="flex items-center justify-between mb-2">
                <h3 className="font-semibold">Filters</h3>
                <button
                    onClick={clearAll}
                    className="text-xs text-blue-600 hover:underline"
                    title="Clear all side filters"
                >
                    Clear
                </button>
            </div>

            <div className="mb-4">
                <h4 className="text-sm font-medium mb-2">Venues</h4>
                <div className="space-y-1 max-h-56 overflow-auto pr-1">
                    {venuesSorted.length === 0 && <div className="text-xs text-gray-400">No venues available</div>}
                    <label className={`flex items-center gap-2 text-sm ${isAllVenuesSelected ? 'text-blue-600 font-medium' : ''}`}>
                        <input
                            type="checkbox"
                            readOnly
                            checked={isAllVenuesSelected}
                            onClick={() => onChange({ ...filters, venues: undefined })}
                        />
                        <span>All</span>
                    </label>
                    {venuesSorted.map(v => (
                        <label key={v} className="flex items-center gap-2 text-sm">
                            <input
                                type="checkbox"
                                checked={filters.venues?.includes(v) || false}
                                onChange={() => toggleVenue(v)}
                            />
                            <span className="truncate">{v}</span>
                        </label>
                    ))}
                </div>
            </div>

            <div>
                <h4 className="text-sm font-medium mb-2">Years</h4>
                <div className="space-y-1 max-h-44 overflow-auto pr-1">
                    {yearsSorted.length === 0 && <div className="text-xs text-gray-400">No years available</div>}
                    <label className={`flex items-center gap-2 text-sm ${isAllYearsSelected ? 'text-blue-600 font-medium' : ''}`}>
                        <input
                            type="checkbox"
                            readOnly
                            checked={isAllYearsSelected}
                            onClick={() => onChange({ ...filters, years: undefined })}
                        />
                        <span>All</span>
                    </label>
                    {yearsSorted.map(y => (
                        <label key={y} className="flex items-center gap-2 text-sm">
                            <input
                                type="checkbox"
                                checked={filters.years?.includes(y) || false}
                                onChange={() => toggleYear(y)}
                            />
                            <span>{y}</span>
                        </label>
                    ))}
                </div>
            </div>
        </aside>
    );
}
