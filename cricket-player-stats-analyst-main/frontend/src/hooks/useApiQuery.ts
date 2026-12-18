import { useEffect, useRef, useState } from "react";
import { getApiErrorMessage } from "../lib/api";

export interface ApiQueryState<T> {
  data: T | null;
  loading: boolean;
  error: string | null;
  refresh: () => void;
}

export function useApiQuery<T>(
  queryKey: string,
  request: (signal: AbortSignal) => Promise<T>,
): ApiQueryState<T> {
  const requestRef = useRef(request);
  const [revision, setRevision] = useState(0);
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  requestRef.current = request;

  useEffect(() => {
    const controller = new AbortController();
    let active = true;
    setData(null);
    setLoading(true);
    setError(null);
    requestRef.current(controller.signal)
      .then((result) => {
        if (active) setData(result);
      })
      .catch((reason: unknown) => {
        if (active && !controller.signal.aborted) setError(getApiErrorMessage(reason));
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
      controller.abort();
    };
  }, [queryKey, revision]);

  return { data, loading, error, refresh: () => setRevision((value) => value + 1) };
}
