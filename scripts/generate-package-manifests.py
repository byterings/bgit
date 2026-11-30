#!/usr/bin/env python3
"""Generate versioned package-manager manifests from release archives."""
import hashlib
import json
import pathlib
import sys

version, out_dir = sys.argv[1], pathlib.Path(sys.argv[2])
repo = "https://github.com/byterings/bgit/releases/download/v" + version
manifest_dir = out_dir / "manifests"
manifest_dir.mkdir(parents=True, exist_ok=True)

def digest(name):
    h = hashlib.sha256()
    with (out_dir / name).open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def archive(os_name, arch, ext):
    return f"bgit_{version}_{os_name}_{arch}.{ext}"

windows = {arch: {"url": f"{repo}/{archive('windows', arch, 'zip')}",
                  "hash": digest(archive('windows', arch, 'zip'))}
           for arch in ("amd64", "arm64")}
(manifest_dir / "winget" / "manifests" / "b" / "ByteRings" / "bgit" / version).mkdir(parents=True, exist_ok=True)
winget_dir = manifest_dir / "winget" / "manifests" / "b" / "ByteRings" / "bgit" / version
(winget_dir / "ByteRings.bgit.yaml").write_text(
    f"PackageIdentifier: ByteRings.bgit\nPackageVersion: {version}\n"
    "DefaultLocale: en-US\nManifestType: version\nManifestVersion: 1.6.0\n")
(winget_dir / "ByteRings.bgit.installer.yaml").write_text(
    f"PackageIdentifier: ByteRings.bgit\nPackageVersion: {version}\n"
    "InstallerType: zip\n"
    "Installers:\n" + "".join(
        f"  - Architecture: {arch}\n    NestedInstallerType: portable\n"
        f"    NestedInstallerFiles:\n      - RelativeFilePath: bgit-windows-{arch}/bgit.exe\n"
        f"        PortableCommandAlias: bgit.exe\n    InstallerUrl: {entry['url']}\n"
        f"    InstallerSha256: {entry['hash'].upper()}\n"
        for arch, entry in (("x64", windows["amd64"]), ("arm64", windows["arm64"]))
    ) + "ManifestType: installer\nManifestVersion: 1.6.0\n")
(winget_dir / "ByteRings.bgit.locale.en-US.yaml").write_text(
    f"PackageIdentifier: ByteRings.bgit\nPackageVersion: {version}\n"
    "PackageLocale: en-US\nPublisher: ByteRings\nPackageName: bgit\n"
    "License: MIT\nShortDescription: Multi-Git identity manager\n"
    "PackageUrl: https://bgitcli.com\nManifestType: defaultLocale\nManifestVersion: 1.6.0\n")

(manifest_dir / "scoop").mkdir(exist_ok=True)
(manifest_dir / "scoop" / "bgit.json").write_text(json.dumps({
    "version": version,
    "description": "Multi-Git identity manager",
    "homepage": "https://bgitcli.com",
    "license": "MIT",
    "depends": "git",
    "architecture": {"64bit": {"url": windows["amd64"]["url"], "hash": windows["amd64"]["hash"],
                                  "extract_dir": "bgit-windows-amd64", "bin": [["bgit.exe", "bgit"]]},
                      "arm64": {"url": windows["arm64"]["url"], "hash": windows["arm64"]["hash"],
                                 "extract_dir": "bgit-windows-arm64", "bin": [["bgit.exe", "bgit"]]}},
    "checkver": {"github": "https://github.com/byterings/bgit"},
    "autoupdate": {"architecture": {
        "64bit": {"url": "https://github.com/byterings/bgit/releases/download/v$version/bgit_$version_windows_amd64.zip",
                  "hash": {"url": "https://github.com/byterings/bgit/releases/download/v$version/SHA256SUMS",
                           "find": "([a-fA-F0-9]{64})\\s+\\./bgit_$version_windows_amd64\\.zip"}},
        "arm64": {"url": "https://github.com/byterings/bgit/releases/download/v$version/bgit_$version_windows_arm64.zip",
                  "hash": {"url": "https://github.com/byterings/bgit/releases/download/v$version/SHA256SUMS",
                           "find": "([a-fA-F0-9]{64})\\s+\\./bgit_$version_windows_arm64\\.zip"}}}}
}, indent=2) + "\n")

(manifest_dir / "homebrew").mkdir(exist_ok=True)
darwin = {arch: archive("darwin", arch, "tar.gz") for arch in ("amd64", "arm64")}
(manifest_dir / "homebrew" / "bgit.rb").write_text(f'''class Bgit < Formula
  desc "Multi-Git identity manager"
  homepage "https://bgitcli.com"
  version "{version}"
  license "MIT"
  depends_on "git"

  on_macos do
    on_intel do
      url "{repo}/{darwin['amd64']}"
      sha256 "{digest(darwin['amd64'])}"
    end
    on_arm do
      url "{repo}/{darwin['arm64']}"
      sha256 "{digest(darwin['arm64'])}"
    end
  end

  def install
    executable = Hardware::CPU.arm? ? "arm64" : "amd64"
    bin.install "bgit-darwin-#{{executable}}/bgit-darwin-#{{executable}}" => "bgit"
  end

  test do
    assert_match version.to_s, shell_output("#{{bin}}/bgit --version")
  end
end
''')

(manifest_dir / "aur").mkdir(exist_ok=True)
aur_archives = {arch: archive("linux", arch, "tar.gz") for arch in ("amd64", "arm64")}
(manifest_dir / "aur" / "PKGBUILD").write_text(f'''# Generated for bgit v{version}; submit to the ByteRings AUR package when reviewed.
pkgname=bgit-bin
pkgver={version}
pkgrel=1
pkgdesc="Multi-Git identity manager"
arch=('x86_64' 'aarch64')
url="https://bgitcli.com"
license=('MIT')
depends=('git')
provides=('bgit')
conflicts=('bgit')
source_x86_64=("{repo}/{aur_archives['amd64']}")
source_aarch64=("{repo}/{aur_archives['arm64']}")
sha256sums_x86_64=('{digest(aur_archives['amd64'])}')
sha256sums_aarch64=('{digest(aur_archives['arm64'])}')
package() {{
  if [[ $CARCH == x86_64 ]]; then binary=amd64; else binary=arm64; fi
  install -Dm755 "${{srcdir}}/bgit-linux-$binary/bgit-linux-$binary" "${{pkgdir}}/usr/bin/bgit"
  install -Dm644 "${{srcdir}}/bgit-linux-$binary/LICENSE" "${{pkgdir}}/usr/share/licenses/${{pkgname}}/LICENSE"
}}
''')
(manifest_dir / "aur" / ".SRCINFO").write_text(f'''pkgbase = bgit-bin
\tpkgdesc = Multi-Git identity manager
\tpkgver = {version}
\tpkgrel = 1
\turl = https://bgitcli.com
\tarch = x86_64
\tarch = aarch64
\tlicense = MIT
\tdepends = git
\tprovides = bgit
\tconflicts = bgit
\tsource_x86_64 = {repo}/{aur_archives['amd64']}
\tsource_aarch64 = {repo}/{aur_archives['arm64']}
\tsha256sums_x86_64 = {digest(aur_archives['amd64'])}
\tsha256sums_aarch64 = {digest(aur_archives['arm64'])}

pkgname = bgit-bin
''')
