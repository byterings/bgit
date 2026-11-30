#!/usr/bin/env bash
set -euo pipefail

version=$1
go_arch=$2
binary=$3
out_dir=$4
case "$go_arch" in
  amd64) rpm_arch=x86_64 ;;
  arm64) rpm_arch=aarch64 ;;
  *) echo "unsupported RPM architecture: $go_arch" >&2; exit 2 ;;
esac

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p "$work"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS}
install -m 0755 "$binary" "$work/SOURCES/bgit"
install -m 0644 LICENSE "$work/SOURCES/LICENSE"
rpmbuild -bb --target "$rpm_arch" --define "_topdir $work" --define "pkg_version $version" \
  packaging/rpm/bgit.spec
install -m 0644 "$work/RPMS/$rpm_arch/bgit-$version-1.$rpm_arch.rpm" "$out_dir/"
