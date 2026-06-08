export interface Paper {
  title: string;
  authors: string;
  abstract: string;
  url: string;
  pdf: string;
  year: number;
  venue: string;
  hash: string;
}

export interface Filters {
  year?: number;
  venue?: string;

  years?: number[];
  venues?: string[];

  q?: string;

  page?: number;
  pageSize?: number;
}

export interface MetaData {
  venues: string[];
  years: number[];
}

export interface PaperListResponse {
  items: Paper[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
  venues: string[];
  years: number[];
}