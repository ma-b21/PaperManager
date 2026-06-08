import type { Paper, Filters, MetaData, PaperListResponse } from './types';

// 切换 Mock 模式和真实 API
export const USE_MOCK = false;

const API_BASE = '/api';

// ==================== Mock 数据 ====================
export const mockPapers: Paper[] = [
  {
    title: "Advanced Memory Safety Techniques in Modern Systems",
    authors: "Zhang Wei, Li Ming, Wang Xiaoming",
    abstract: "This paper presents novel approaches to memory safety in contemporary computing systems. We introduce a new framework that combines static analysis with runtime verification to prevent common vulnerabilities such as buffer overflows and use-after-free errors.",
    url: "https://example.com/paper1",
    pdf: "https://example.com/paper1.pdf",
    year: 2024,
    venue: "Usenix Security",
    hash: "abc123"
  },
  {
    title: "Machine Learning Approaches to Vulnerability Detection",
    authors: "Chen Yong, Liu Hua",
    abstract: "We propose a deep learning model that automatically identifies security vulnerabilities in source code. Our approach achieves 95% accuracy on benchmark datasets and can detect previously unknown vulnerability patterns.",
    url: "https://example.com/paper2",
    pdf: "https://example.com/paper2.pdf",
    year: 2024,
    venue: "CCS",
    hash: "def456"
  },
  {
    title: "Blockchain Security: Current Challenges and Future Directions",
    authors: "Wu Dan, Zhao Lei",
    abstract: "An comprehensive survey of blockchain security issues, covering consensus mechanisms, smart contract vulnerabilities, and privacy-preserving techniques. We identify key challenges and propose future research directions.",
    url: "https://example.com/paper3",
    pdf: "https://example.com/paper3.pdf",
    year: 2025,
    venue: "NDSS",
    hash: "ghi789"
  },
  {
    title: "Zero Trust Architecture for Cloud Computing",
    authors: "Li Qiang, Sun Mei",
    abstract: "This paper presents a comprehensive zero trust architecture specifically designed for cloud computing environments. We demonstrate how this approach can significantly reduce attack surface and improve security posture.",
    url: "https://example.com/paper4",
    pdf: "https://example.com/paper4.pdf",
    year: 2025,
    venue: "S&P",
    hash: "jkl012"
  }
];

// 从论文列表中提取元数据
const extractMetaData = (papers: Paper[]): MetaData => {
  const venues = [...new Set(papers.map(p => p.venue))].sort();
  const years = [...new Set(papers.map(p => p.year))].sort((a, b) => b - a);
  return { venues, years };
};

// ==================== Mock API ====================
const fetchPapersMock = async (filters: Filters = {}): Promise<PaperListResponse> => {
  // 模拟网络延迟
  await new Promise(resolve => setTimeout(resolve, 300));

  let filtered = [...mockPapers];

  if (filters.year) {
    filtered = filtered.filter((p) => p.year === filters.year);
  }

  if (filters.years && filters.years.length > 0) {
    const yearsSet = new Set(filters.years);
    filtered = filtered.filter((p) => yearsSet.has(p.year));
  }

  if (filters.venue) {
    filtered = filtered.filter((p) => p.venue === filters.venue);
  }

  if (filters.venues && filters.venues.length > 0) {
    const venuesSet = new Set(filters.venues);
    filtered = filtered.filter((p) => venuesSet.has(p.venue));
  }

  if (filters.q) {
    const query = filters.q.toLowerCase();
    filtered = filtered.filter((p) =>
      p.title.toLowerCase().includes(query) ||
      p.abstract.toLowerCase().includes(query) ||
      p.authors.toLowerCase().includes(query)
    );
  }

  const pageSize = filters.pageSize ?? 10;
  const total = filtered.length;
  const totalPages = total === 0 ? 0 : Math.ceil(total / pageSize);
  const page = Math.min(Math.max(filters.page ?? 1, 1), Math.max(totalPages, 1));
  const start = (page - 1) * pageSize;
  const items = filtered.slice(start, start + pageSize);

  const meta = extractMetaData(filtered);

  return {
    items,
    total,
    page,
    pageSize,
    totalPages,
    venues: meta.venues,
    years: meta.years,
  };
};

const fetchMetaDataMock = async (): Promise<MetaData> => {
  await new Promise(resolve => setTimeout(resolve, 200));
  return extractMetaData(mockPapers);
};

// ==================== 真实 API ====================
const fetchPapersReal = async (filters: Filters = {}): Promise<PaperListResponse> => {
  const params = new URLSearchParams();
  if (filters.year) params.append('year', String(filters.year));
  if (filters.venue) params.append('venue', filters.venue);
  if (filters.q) params.append('q', filters.q);
  if (filters.years) filters.years.forEach((y) => params.append('years', String(y)));
  if (filters.venues) filters.venues.forEach((v) => params.append('venues', v));
  if (filters.page) params.append('page', String(filters.page));
  if (filters.pageSize) params.append('pageSize', String(filters.pageSize));

  const response = await fetch(`${API_BASE}/papers?${params}`);
  if (!response.ok) throw new Error('Failed to fetch papers');
  const data = await response.json();
  return {
    ...data,
    venues: data.venues ?? [],
    years: data.years ?? [],
  };
};

const fetchMetaDataReal = async (): Promise<MetaData> => {
  const response = await fetch(`${API_BASE}/metadata`);
  if (!response.ok) throw new Error('Failed to fetch metadata');
  return response.json();
};

// ==================== 导出的 API ====================
export const fetchPapers = USE_MOCK ? fetchPapersMock : fetchPapersReal;
export const fetchMetaData = USE_MOCK ? fetchMetaDataMock : fetchMetaDataReal;