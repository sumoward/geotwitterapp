# AI Lessons Learned — geotwitterapp

This page captures what I learned while building, modernizing, and testing **geotwitterapp** with AI coding tools.

## Key Takeaways

- Modernizing a 2018 Twitter app with AI required careful security review around reverse proxies, chained proxy hosts, and cross-site submission protection on metered search endpoints.
- Moving API credentials strictly to environment variables with a `.env.example` prevented accidental secret exposure.
- Treating search as on-demand rather than a background stream kept rate-limit usage predictable.

## Workflow Notes

- I keep verification automated (unit tests, linters, or offline checks) so AI-assisted changes are validated objectively rather than by eye.
- I review security-sensitive paths—credentials, proxy headers, serialization, and file I/O—explicitly before publishing a repository.
