import { Search } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../api.js'
import { EmptyState, ErrorBox, SkeletonGrid } from '../components/Feedback.jsx'
import PostCard from '../components/PostCard.jsx'
import { CATEGORIES } from '../constants.js'

const PAGE_SIZE = 12
const TYPES = [
  { value: '', label: 'All' },
  { value: 'LOST', label: 'Lost' },
  { value: 'FOUND', label: 'Found' },
]

export default function Home() {
  // Filters live in the URL (?q=wallet&type=FOUND), so a search can be shared as a link.
  const [params, setParams] = useSearchParams()
  const q = params.get('q') || ''
  const type = params.get('type') || ''
  const category = params.get('category') || ''
  const status = params.get('status') || 'open'

  const [searchText, setSearchText] = useState(q)
  const [posts, setPosts] = useState([])
  const [total, setTotal] = useState(0)
  // Which filter combination the list on screen belongs to. While it differs
  // from the current one, the new list is still loading.
  const filterKey = JSON.stringify([q, type, category, status])
  const [loadedKey, setLoadedKey] = useState(null)
  const [error, setError] = useState({ key: null, message: '' })
  const loading = loadedKey !== filterKey

  const setFilter = (key, value) => {
    const next = new URLSearchParams(params)
    if (value) next.set(key, value)
    else next.delete(key)
    setParams(next, { replace: true })
  }

  // Keep the box in sync when the URL changes (for example the Back button).
  // Adjusting state while rendering avoids an extra render from an effect.
  const [lastQ, setLastQ] = useState(q)
  if (q !== lastQ) {
    setLastQ(q)
    setSearchText(q)
  }

  // Wait until the user stops typing for 300 ms before searching ("debounce").
  useEffect(() => {
    const timer = setTimeout(() => {
      if (searchText.trim() !== q) setFilter('q', searchText.trim())
    }, 300)
    return () => clearTimeout(timer)
  }, [searchText]) // eslint-disable-line react-hooks/exhaustive-deps

  // Load the first page again whenever a filter changes.
  useEffect(() => {
    let cancelled = false // ignore old answers if the user changed filters meanwhile
    api('/posts', { query: { q, type, category, status, limit: PAGE_SIZE } })
      .then((page) => {
        if (cancelled) return
        setPosts(page.items)
        setTotal(page.total)
      })
      .catch((err) => !cancelled && setError({ key: filterKey, message: err.message }))
      .finally(() => !cancelled && setLoadedKey(filterKey))
    return () => {
      cancelled = true
    }
  }, [q, type, category, status, filterKey])

  const loadMore = async () => {
    try {
      const page = await api('/posts', { query: { q, type, category, status, limit: PAGE_SIZE, offset: posts.length } })
      setPosts((current) => [...current, ...page.items])
    } catch (err) {
      setError({ key: filterKey, message: err.message })
    }
  }

  const filtered = q || type || category || status !== 'open'

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Lost and found at CEDT</h1>
          <p>Items found in classrooms and labs, and things people are looking for.</p>
        </div>
        <div className="page-head-actions">
          <Link to="/new?type=LOST" className="btn btn-ghost">I lost something</Link>
          <Link to="/new?type=FOUND" className="btn btn-primary">I found something</Link>
        </div>
      </div>

      <section className="filters">
        <label className="search-box">
          <Search size={18} />
          <input
            type="search"
            placeholder="Search: wallet, AirPods, ENG4 301…"
            value={searchText}
            onChange={(event) => setSearchText(event.target.value)}
            aria-label="Search posts"
          />
        </label>

        <div className="segmented" role="group" aria-label="Post type">
          {TYPES.map((option) => (
            <button
              key={option.value}
              className={type === option.value ? 'active' : ''}
              onClick={() => setFilter('type', option.value)}
            >
              {option.label}
            </button>
          ))}
        </div>

        <select value={category} onChange={(event) => setFilter('category', event.target.value)} aria-label="Category">
          <option value="">All categories</option>
          {CATEGORIES.map((c) => (
            <option key={c.value} value={c.value}>
              {c.label}
            </option>
          ))}
        </select>

        <label className="toggle">
          <input
            type="checkbox"
            checked={status === 'all'}
            onChange={(event) => setFilter('status', event.target.checked ? 'all' : '')}
          />
          Show returned items
        </label>
      </section>

      <ErrorBox>{error.key === filterKey ? error.message : ''}</ErrorBox>

      {loading ? (
        <SkeletonGrid />
      ) : posts.length === 0 ? (
        <EmptyState title={filtered ? 'Nothing matches your search' : 'No items yet'}>
          <p>
            {filtered
              ? 'Try a shorter word, check the spelling, or include returned items. If you lost something, report it so people can contact you when it turns up.'
              : 'When someone reports a lost or found item, it will appear here.'}
          </p>
          <div className="actions">
            {filtered && (
              <button className="btn btn-ghost" onClick={() => { setSearchText(''); setParams({}, { replace: true }) }}>
                Clear filters
              </button>
            )}
            <Link to="/new?type=LOST" className="btn btn-ghost">Report a lost item</Link>
          </div>
        </EmptyState>
      ) : (
        <>
          <p className="result-count">
            {total} {total === 1 ? 'item' : 'items'}
          </p>
          <div className="grid">
            {posts.map((post) => (
              <PostCard key={post.id} post={post} />
            ))}
          </div>
          {posts.length < total && (
            <div className="center">
              <button className="btn btn-ghost" onClick={loadMore}>
                Show more
              </button>
            </div>
          )}
        </>
      )}
    </>
  )
}
