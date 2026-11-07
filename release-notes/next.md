## Added
- Toolbox > x5Guard™ > Diagnostics: AniketosHEN now notes every system part it looks for and sends the AniketosHEN team a report of what is missing on your firmware whenever something new is missing (Send reports automatically, on by default, can be turned off there; console IDs, IP addresses and user names are removed), so problems can be fixed.

## Changed

## Fixed
- System keyboard: the number pad (IP address, DNS and PIN fields) shows its digits again, instead of console glyphs, when the last keyboard was closed on a glyph page.
- Console sound on the controller speaker now works on firmware 13.42 and newer too (it stayed silent there).
- Startup: AniketosHEN now loads on every restart with older payload loaders (for example the 5.50 WebKit exploit), instead of only the first time after its data folder was deleted.
- Home Video Background: a 4K wallpaper video no longer makes the console ask you to close your game when you go back to Home; your picture shows until the game is closed, then the video carries on.
- Media player: the track length no longer shows the clock and the elapsed time no longer flickers while music plays in the Control Center.
- Profile: a large animated GIF avatar no longer freezes the console and ends in a system software error, and large GIF avatars appear again after a reboot or signing in again; a GIF too big to use is shown still with a message.
- Start-up safety: unloading AniketosHEN from the menu, or restarting or turning off the console while it runs in recovery mode, no longer counts as a failed start and no longer makes the next start run in safe mode.
- Performance overlay: long readings stay on one line instead of breaking onto a second one.
