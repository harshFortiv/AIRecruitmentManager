import { useState } from 'react'

export function useTablePagination<T>(rows: T[], resetKey: string, pageSize = 10) {
  const [pagination, setPagination] = useState({ resetKey, page: 1 })
  const page = pagination.resetKey === resetKey ? pagination.page : 1
  const pageCount = Math.max(1, Math.ceil(rows.length / pageSize))
  const currentPage = Math.min(page, pageCount)
  return {
    pageRows: rows.slice((currentPage - 1) * pageSize, currentPage * pageSize),
    page: currentPage,
    pageCount,
    pageSize,
    setPage: (nextPage: number) => setPagination({
      resetKey,
      page: Math.max(1, Math.min(nextPage, pageCount)),
    }),
  }
}
