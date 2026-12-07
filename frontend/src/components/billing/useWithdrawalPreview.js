import { useQuery } from "@tanstack/react-query";

import { fetchWithdrawalPreview } from "../../api";

// The amounts a withdrawal sent now would refund and retain, from the server
// (the same function the refund uses). Always fresh and never retried
// silently: the person must see the amounts before they can confirm, and a
// failure has to be visible rather than hidden behind a spinner.
export function useWithdrawalPreview(enabled) {
  return useQuery({
    queryKey: ["withdrawal-preview"],
    queryFn: fetchWithdrawalPreview,
    enabled,
    staleTime: 0,
    gcTime: 0,
    retry: false,
    refetchOnWindowFocus: false,
  });
}

// True once the amounts are on screen: a confirming button stays disabled
// until then. A preview that says nothing was paid also counts as shown.
export function previewReady(query) {
  return query.isSuccess && !query.isFetching && Boolean(query.data);
}
