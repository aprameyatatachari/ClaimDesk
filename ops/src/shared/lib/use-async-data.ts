import { useCallback, useEffect, useRef, useState } from "react"

interface AsyncState<T> {
  /** Version of the dependency set the stored result belongs to. */
  version: number
  data: T | null
  error: Error | null
}

interface AsyncOptions {
  /** Detail forms can hold unsaved edits, so they refresh explicitly instead. */
  refreshOnFocus?: boolean
}

export function useRefreshOnFocus(callback: () => void) {
  useEffect(() => {
    const handleFocus = () => callback()
    const handleVisibility = () => {
      if (document.visibilityState === "visible") callback()
    }
    window.addEventListener("focus", handleFocus)
    document.addEventListener("visibilitychange", handleVisibility)
    return () => {
      window.removeEventListener("focus", handleFocus)
      document.removeEventListener("visibilitychange", handleVisibility)
    }
  }, [callback])
}

export function useAsyncData<T>(load: () => Promise<T>, deps: unknown[], options: AsyncOptions = {}) {
  const { refreshOnFocus = true } = options
  const [version, setVersion] = useState(0)
  const [state, setState] = useState<AsyncState<T>>({
    version: -1,
    data: null,
    error: null,
  })
  const loadRef = useRef(load)

  useEffect(() => {
    loadRef.current = load
  })

  useEffect(() => {
    let active = true
    loadRef.current().then(
      (data) => {
        if (active) setState({ version, data, error: null })
      },
      (error: unknown) => {
        if (active) {
          setState({
            version,
            data: null,
            error: error instanceof Error ? error : new Error("Unable to load this page."),
          })
        }
      },
    )
    return () => {
      active = false
    }
    // The caller controls reloads through the dependency list.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, version])

  const reload = useCallback(() => setVersion((value) => value + 1), [])
  const noFocusRefresh = useCallback(() => undefined, [])
  useRefreshOnFocus(refreshOnFocus ? reload : noFocusRefresh)

  // Loading is derived, so a reload flags itself without an extra render pass.
  const loading = state.version !== version
  const isCurrent = !loading
  return {
    data: state.data,
    error: isCurrent ? state.error : null,
    loading,
    reload,
  }
}
