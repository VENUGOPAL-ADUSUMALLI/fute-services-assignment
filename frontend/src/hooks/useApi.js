import { useCallback, useEffect, useState } from "react";
import { errorMessage } from "../api/client.js";

/** Small data-fetching hook: const { data, loading, error, reload } = useApi(() => api.call(), [deps]). */
export default function useApi(fetcher, deps = []) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const reload = useCallback(() => {
    let cancelled = false;
    setLoading(true);
    setError("");
    fetcher()
      .then((result) => { if (!cancelled) setData(result); })
      .catch((err) => { if (!cancelled) setError(errorMessage(err)); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  useEffect(() => reload(), [reload]);
  return { data, loading, error, reload, setData };
}
