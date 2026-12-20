# Collection directory

The viewer builds a local search index from the generated scene at startup.
Search includes titles, categories, tags, room names, collection names and
available abstracts. Each whitespace-separated term must occur somewhere
in the same record. Matching ignores case and combining accents. Source
documents are never fetched.

In wing layouts the collection selector lists wings in physical order with
document counts, gallery names and sides. Its filter intersects with the
current room and nearby shelf filters. A scene without a wing plan hides
the selector. Filtering preserves the active walking destination.

Results retain scene order and appear in pages of 100. Following a related
work clears filters and opens the page containing its unique identifier,
even when multiple works have the same title. The abstract dialog and
directory show the gallery and wing side alongside the room and shelf.

Run the independent directory tests with
`time timeout -k 1s 5s node tests/test_directory.js`.
