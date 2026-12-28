# sports-epg

XMLTV guide for Australian Fox Sports and free-to-air channels, UK Sky Sports / TNT Sports and US sports channels, rebuilt every 4 hours by GitHub Actions.

Sources: Jinx8004NEW/FoxtelEPG (Fox), matthuisman/i.mjh.nz (Australian free-to-air), farleyflex/epg-guide (UK and US) and acidjesuz/EPGTalk (extra US channels).

## How updates are published

Every build replaces the previous "Update guide" commit (`publish_guide.sh`), so the history holds the code and one
copy of the guide. If you have an older clone, take a fresh one rather than merging or pulling into it, and do not
commit the built files (`epg.xml`, `epg.xml.gz`, `now.json`, `channels.json`, `art/match`, `match_pictures.json`,
`show_pictures.json`) together with code.
