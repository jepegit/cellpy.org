# cellpy.org
web pages for the cellpy.org site


## Updating the website

The site is the `html` folder. The server checks this repository once a minute,
so a change pushed or merged to `master` is live within about a minute.

Edit files here, not on the server: if a file is changed on the server, updates
stop until that change is removed. How the updates work and how to check them is
described in [maehlen.net/deploy](https://github.com/jepegit/maehlen.net/tree/master/deploy).

## The front page

- `html/index.html` holds the text, `html/style.css` the look. There is no build step.
- The three plots are real cellpy results from the rate test that ships with
  cellpy. To redraw them after changing `tools/build_figures.py`, run
  `uv run tools/build_figures.py`. It writes the plots into `html/index.html`,
  between the `<!-- figure:... -->` comments. The numbers in the text and tables
  are typed by hand, so check them if the example data changes.
- To look at the page before publishing:
  `uv run python -m http.server -d html`, then open http://localhost:8000.
- The font is [Figtree](https://github.com/erikdkennedy/figtree) (SIL Open Font
  License, in `html/fonts`), served from here so visitors make no requests to
  other sites.
