# Catscraper

**Live: https://catscraper.saemyname.workers.dev**

[![A cat tower in front of a full moon. Kay and Leo sit on the two lowest storeys beside white houses with their names, and a white cat walks past a woven box on storey 3.](cover.jpg)](https://catscraper.saemyname.workers.dev)

One cat tower at night, built by everyone who visits. Make a cat, choose its storey, and leave it on top. Type a number to go straight to a storey. Any cat can be photographed as a poster or as four cuts. Kay and Leo live at the bottom.

- `site/`: the page (three.js, no build step)
- `server/`: a Cloudflare Worker that serves the page and keeps the cats
- `3D Models/leo/`: Leo's model for the web, and the Blender code that makes it

## Run

```bash
cd server
npm install
npm run dev      # http://localhost:8671
npm test
npm run deploy
```

Add `?demo` to the address to see sample cats without saving anything.

## Rebuild the model

```bash
cd "3D Models/leo/web"
BODY=grain blender -b --factory-startup -P ../code/web_export.py -- "$PWD"
```

`poses.html` in the same folder shows every build in every pose.
