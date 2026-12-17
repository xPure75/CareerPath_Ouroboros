import { useEffect, useState } from "react";

// Runs `load` whenever `deps` change and tracks loading / error / data.
// A newer request always wins, so fast typing never shows stale results.
export function useApi(load, deps, { skip = false } = {}) {
  const [state, setState] = useState({ data: null, error: null, loading: !skip });

  useEffect(() => {
    if (skip) {
      setState({ data: null, error: null, loading: false });
      return;
    }
    let current = true;
    setState((s) => ({ ...s, error: null, loading: true }));
    load()
      .then((data) => current && setState({ data, error: null, loading: false }))
      .catch((error) => current && setState({ data: null, error, loading: false }));
    return () => {
      current = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, skip]);

  return state;
}
