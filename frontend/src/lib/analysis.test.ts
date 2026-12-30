import { describe, expect, it } from 'vitest'
import { fileProblem, jsonUrl, pdfUrl, rangeText, strip } from './analysis'

describe('strip', () => {
  it('puts a normal value inside the band and an abnormal one outside', () => {
    const normal = strip(90, 70, 100)!
    expect(normal.marker).toBeGreaterThan(normal.from)
    expect(normal.marker).toBeLessThan(normal.to)
    const high = strip(110, 70, 100)!
    expect(high.marker).toBeGreaterThan(high.to)
  })
  it('handles one-sided ranges', () => {
    expect(strip(245, null, 200)).toMatchObject({ from: 0 })
    const hdl = strip(38, 40, null)!
    expect(hdl.to).toBe(100)
    expect(hdl.marker).toBeLessThan(hdl.from)
  })
  it('keeps extreme values on the strip and says so', () => {
    expect(strip(9000, 70, 100)).toMatchObject({ marker: 98, offScale: true })
  })
  it('has nothing to draw without a range', () => expect(strip(5, null, null)).toBeNull())
})

it('describes ranges', () => {
  expect(rangeText({ range_min: 4000, range_max: 10000 })).toBe('4,000 to 10,000')
  expect(rangeText({ range_min: null, range_max: 200 })).toBe('up to 200')
  expect(rangeText({ range_min: 40, range_max: null })).toBe('40 or more')
})

it('checks files before uploading', () => {
  expect(fileProblem({ name: 'a.PDF', size: 10 })).toBeNull()
  expect(fileProblem({ name: 'a.jpg', size: 10 })).toMatch(/PDF/)
  expect(fileProblem({ name: 'a.pdf', size: 11 * 1024 * 1024 })).toMatch(/10 MB/)
})

it('serves samples from static files and real reports from the API', () => {
  expect(jsonUrl('sample-blood-count')).toBe('/samples/blood-count.json')
  expect(pdfUrl('sample-blood-count')).toBe('/samples/blood-count-summary.pdf')
  expect(jsonUrl('abc')).toBe('/api/analyses/abc')
  expect(pdfUrl('abc')).toBe('/api/analyses/abc/report.pdf')
})
