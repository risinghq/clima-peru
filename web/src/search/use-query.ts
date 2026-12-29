import { useNavigate, useSearchParams } from "@solidjs/router";

import { findingsHref, parseQuery, type Query } from "./query.ts";

/** The query in the address, and a way to change part of it. */
export function useQuery() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const query = () => parseQuery(params);

  // A changed search starts again at its first page.
  const change = (part: Partial<Query>) =>
    navigate(findingsHref({ ...query(), page: 1, ...part }), { scroll: false });

  return [query, change] as const;
}
