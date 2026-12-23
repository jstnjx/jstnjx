# Justin’s profile

Open `preview.html` in a browser after extracting the archive. It reads the local artwork and follows the browser’s color scheme. GitHub supplies its own margins and link styling.

## Edit and rebuild

Use Python 3.9 or newer from the archive root. The scripts use the standard library.

- Edit `projects.json` for the two featured products and the eleven linked project cards. The first two entries correspond to the device screenshots and Icon Creator respectively. Each description uses two short lines. Both featured and project card rows span the full README width: each 640-unit SVG occupies exactly half of the 1,280-unit section and places its horizontal padding at the inner edge. The 16-unit transparent SVG gutters are equal across and down the grid and between major sections. A single centered paragraph with line breaks avoids fixed paragraph margins on GitHub. The final row of each section includes the bottom gutter; the footer ends flush. The static hero link slices and the contribution SVG generator use the same gutter. Keep the two images in each row adjacent in the generated HTML without whitespace. With an odd number of project cards, the last project sits on the left and “More projects in the works” fills the right side. The placeholder disappears automatically when the next project is added. It has no link and never contributes to statistics or release rankings.
- Edit the hero, its two website links and spacer directly in `assets/`. The footer animation lives in `art/footer.svg`. The generator splits it into adjacent SVGs so the three text links and the centered innoVis Web Solutions logo work independently inside the README. The logo links to the company homepage. The generator embeds a local copy of the [supplied GitHub avatar](https://avatars.githubusercontent.com/u/315340384?s=200&v=4) from `art/innovis.png`. Edit destinations in `footer()` in `scripts/build.py`. Product screenshots, project marks and stack icons live in `art/`. All 13 project logos and 18 tech stack icons use the same fourth-power squircle with a white outline scaled to the icon size. The release rows reuse the project artwork. Section layout and copy live in `scripts/build.py`.
- Run `python3 -B scripts/build.py --preview` to rebuild from the saved data and regenerate the browser preview offline. Regenerate after editing the inputs because the workflow rewrites README.md.
- Use `python3 -B scripts/build.py --refresh --preview` to also refresh community data and the five latest public releases. The command only writes local files.

## Using the files

The README and assets directory are enough to display the saved profile. For ongoing updates, include the art, scripts, two JSON files and both files in the hidden .github/workflows directory as well. The preview and these notes are optional. The preview is a local review copy and is excluded from workflow updates.

The two workflows target self-hosted Linux x64 runners. If installed and enabled on GitHub, they commit changes to the default branch and require contents write permission. They share a concurrency group to avoid simultaneous README edits. No workflow needs a personal access token.

The group and star buttons show the count alongside each icon. Counts from 10,000 upward use compact units. Their link titles and image alt text contain the current counts. The buttons use the templates in `art/hero-*.svg`. The hourly job refreshes the follower count and sums stars received across all public repositories owned by jstnjx. An incomplete repository list preserves both saved counters. The job also queries the public Unfolded.Tools statistics endpoint plus the latest stable release for each linked GitHub repository. It ranks repositories by release publication time and displays the five most recent, with one entry per repository. Each version links to its GitHub release page. The newest release uses the original green background. Each older row is one shade lighter in both themes. Failed sources retain saved values. A complete failure leaves the existing files in place. The daily job preserves the original public-only contribution calculation and updates the calendar filename. Content hashes give changed data panels fresh image URLs.

## Project statistics

Project cards show star and download counts as icons with numbers. Image descriptions retain the labels for screen readers. The download count adds published GitHub release asset downloads to the total GitHub Container Registry pulls for that project. The five matching packages are configured using the `container` field in `projects.json`. The Unfolded.Tools asset counter is independent.

The hourly refresh reads the public package page’s Total downloads value once per package. It ignores per-version counts. The generator expands rounded package counts such as 2.56K to 2,560 and records the rounding in the snapshot’s `approximate` field. The initial package counts come from the supplied GitHub Packages overview. A change to GitHub’s page layout can interrupt the refresh. If a source fails, its saved component is retained while the other can still update. The two components are summed from scratch on each run.

Release downloads include all attached files, including prerelease assets, checksums and build records. Automatic GitHub source archives, git clones and unrelated registries are excluded. Totals measure transfer activity, not unique installations. Projects with neither attached assets nor a configured container display their release count. Bundle Builder shows its integration limit.

The hourly workflow reuses the public repository list for stars and latest-release data for versions. Download counts refresh separately for each repository. If a request fails or returns an incomplete page, the corresponding saved figures remain available. Changed cards get new filenames to refresh cached images.

## Snapshot and credits

The original profile artwork, project marks, statistics and calendar came from [jstnjx/jstnjx](https://github.com/jstnjx/jstnjx/tree/4323bb3aec1fd58c614bfd8e2a6912d531ffe7e5). The calendar ends on 18 December 2026. The App icons figure uses the totalAppIcons field, which includes TV app icons. The five release entries come from public GitHub release data.

The product images show the [UC Remote](https://ucremote.app/) dashboard and home screen and the [Unfolded.Tools](https://unfolded.tools/) Icon Creator and Remote 3 artwork. The UC Virtual Remote card uses a custom cube symbol and its initial combined total includes the rounded 1.11K container pulls from the supplied overview. Stack artwork comes from [Skill Icons](https://github.com/tandpfun/skill-icons). The original Material Symbols and Skill Icons license files are in the assets directory.
