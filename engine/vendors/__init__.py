"""One module per API: a class per operation it serves, named after the operation (google_maps/places/search ->
google_maps_places_search), each called as the API's own documentation says, with default settings unless noted.
A class has search(s), the first page of a search of inputs.json as the run asks it; page(s, n, prev), page n (from 1)
for the depth, None when the answer before (prev) has no page after it; or depth(s, left), the depth in one run (an
Apify Actor), with what is left of its budget; records(json), the records of an answer, each a dict with its `id`; and
balance(), what the account has left, at the module's level. Each returns the raw answer of one call (engine.http)."""
