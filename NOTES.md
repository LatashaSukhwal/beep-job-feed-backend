What broke: min_years used the highest number in the text ("0-2 yrs" became 2), city aliases only matched exact case, and dedupe was case-sensitive and compared the raw city.
What I changed: min_years now uses the lowest number, alias lookup lowercases first, dedupe compares lowercased company/title and the normalized city.
search() is in jobfeed/feed.py: city and title filters are case-insensitive, fresher_only defaults to True, results are newest first, and the input list is never changed.
Added a small clean() helper (dedupe + city normalization) so the API and fresher_feed share it.
GET /jobs and GET /health are in jobfeed/api.py (FastAPI). Bad input returns HTTP 400 with a JSON error.
I kept the original tests as they were and added tests/test_search.py; all 23 tests pass and I tried the endpoints on a local server.
Dropped: pagination, URL-based dedupe (the URL is not part of the duplicate key), and the frontend and deployment parts of ISSUE.md.
Limits: q only searches the job title; Delhi and New Delhi count as one city; "fresher" means the lowest years accepted is 1 or less.
