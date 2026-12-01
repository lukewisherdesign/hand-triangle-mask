# Security and privacy

- The viewer runs a Python script inside Blender. Only run `fit_viewer_panel.py` and the `.bat` files from this repository or its official release zip, and read any changed copy before running it.
- Face measurements are personal data. Do not post them, or photos of a person, in issues or pull requests.
- There are no credentials, network calls or accounts in this project. The sidebar code does not use the network, start other programs or run text as code, and the privacy check fails if that ever changes.
- **Check your download.** On the Releases page GitHub shows a SHA-256 checksum for each file. In PowerShell, `Get-FileHash hand-triangle-mask-vX.Y.Z.zip` must print the same value. Do not use a copy of the model or the scripts from anywhere else: a tampered .blend file can carry code that runs if Blender's **Auto Run Python Scripts** is on. The released model contains no auto-run scripts and its drivers are plain arithmetic.
- Every push and pull request runs `tools/privacy_check.py`, which looks for secrets, personal data, hidden image data, forbidden files, hidden characters (Trojan Source), unsafe code and leaks in the whole Git history. GitHub secret scanning and push protection are on.
- Report a security problem privately through GitHub's **Report a vulnerability** button on the repository's **Security** tab, rather than in a public issue.
