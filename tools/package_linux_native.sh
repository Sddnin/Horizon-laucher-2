#!/usr/bin/env bash
# Build native Debian and RPM packages for Horizon Laucher 2.
# Usage: package_linux_native.sh LAUNCHER_BINARY VERSION STAGED_PACKAGING_DIR OUTPUT_DIR
set -euo pipefail

binary=${1:?launcher binary is required}
version=${2:?version is required}
assets=${3:?staged packaging directory is required}
out=${4:?output directory is required}

[[ -f "$binary" ]] || { echo "missing launcher binary: $binary" >&2; exit 1; }
# Resolve the input before entering the temporary Debian metadata directory below.
# dpkg-shlibdeps runs from that directory, so a relative Cargo target path would
# otherwise be interpreted relative to the temporary directory and fail to resolve.
binary=$(realpath -- "$binary")
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+([.-][A-Za-z0-9.]+)?$ ]] || {
  echo "version must be a semantic version, got: $version" >&2; exit 1;
}
[[ -f "$assets/linux/horizon-laucher-2.desktop" ]] || {
  echo "missing staged desktop entry: $assets/linux/horizon-laucher-2.desktop" >&2; exit 1;
}
[[ -d "$assets/icons/hicolor" ]] || {
  echo "missing staged hicolor icons: $assets/icons/hicolor" >&2; exit 1;
}

for command in dpkg-deb dpkg-shlibdeps rpmbuild rpm; do
  command -v "$command" >/dev/null || { echo "required package tool is missing: $command" >&2; exit 1; }
done
[[ "$(dpkg --print-architecture)" == amd64 ]] || {
  echo "Linux native packages currently target x86_64/amd64 only." >&2; exit 1;
}

mkdir -p "$out"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# Common filesystem layout. The desktop Exec target intentionally follows the fork's
# executable name; the Rust binary's internal crate name remains unchanged.
root="$work/root"
install -D -m 0755 "$binary" "$root/usr/bin/horizon-laucher-2"
install -D -m 0644 "$assets/linux/horizon-laucher-2.desktop" \
  "$root/usr/share/applications/horizon-laucher-2.desktop"
while IFS= read -r -d '' icon; do
  relative=${icon#"$assets/icons/hicolor/"}
  install -D -m 0644 "$icon" "$root/usr/share/icons/hicolor/$relative"
done < <(find "$assets/icons/hicolor" -type f \( -name 'horizon.png' -o -name 'horizon.svg' \) -print0)
install -D -m 0644 LICENSE "$root/usr/share/doc/horizon-laucher-2/copyright"
install -D -m 0644 LICENSES/MIT-Horizon.txt \
  "$root/usr/share/doc/horizon-laucher-2/MIT-Horizon.txt"
install -D -m 0644 LICENSES/IMPORTS \
  "$root/usr/share/doc/horizon-laucher-2/LICENSES-IMPORTS"
install -D -m 0644 THIRD_PARTY_NOTICES.md \
  "$root/usr/share/doc/horizon-laucher-2/THIRD_PARTY_NOTICES.md"

# Debian derives exact shared-library package names from the ELF binary on the Ubuntu runner.
deb="$work/deb-root"
cp -a "$root" "$deb"
mkdir -p "$deb/DEBIAN" "$work/debian/debian"
cat > "$work/debian/debian/control" <<CONTROL
Source: horizon-laucher-2
Section: games
Priority: optional
Maintainer: Horizon Laucher 2 contributors
Standards-Version: 4.6.2

Package: horizon-laucher-2
Version: $version
Architecture: amd64
Description: Horizon Laucher 2 desktop game launcher
 A desktop launcher for preparing and starting Horizon game builds.
CONTROL
shlib_dependencies=$(cd "$work/debian" && dpkg-shlibdeps -O -e"$(realpath "$binary")" | sed -n 's/^shlibs:Depends=//p')
[[ -n "$shlib_dependencies" ]] || {
  echo "dpkg-shlibdeps did not return runtime dependencies for $binary" >&2; exit 1;
}
cat > "$deb/DEBIAN/control" <<CONTROL
Package: horizon-laucher-2
Version: $version
Section: games
Priority: optional
Architecture: amd64
Maintainer: Horizon Laucher 2 contributors
Depends: $shlib_dependencies
Description: Horizon Laucher 2 desktop game launcher
 A desktop launcher for preparing and starting Horizon game builds.
CONTROL
chmod 0755 "$deb/DEBIAN"
dpkg-deb --build --root-owner-group "$deb" "$out/Horizon-Laucher-2-PC-Ubuntu_${version}_amd64.deb" >/dev/null

# RPM's automatic ELF dependency generator adds the exact SONAME requirements for this binary.
rpm_top="$work/rpmbuild"
mkdir -p "$rpm_top/BUILD" "$rpm_top/BUILDROOT" "$rpm_top/RPMS" "$rpm_top/SOURCES" "$rpm_top/SPECS" "$rpm_top/SRPMS"
cp "$root/usr/bin/horizon-laucher-2" "$rpm_top/SOURCES/horizon-laucher-2"
cp "$root/usr/share/applications/horizon-laucher-2.desktop" "$rpm_top/SOURCES/horizon-laucher-2.desktop"
mkdir -p "$rpm_top/SOURCES/icons"
cp -a "$root/usr/share/icons/hicolor/." "$rpm_top/SOURCES/icons/"
cp "$root/usr/share/doc/horizon-laucher-2/copyright" "$rpm_top/SOURCES/LICENSE"
cp "$root/usr/share/doc/horizon-laucher-2/MIT-Horizon.txt" "$rpm_top/SOURCES/MIT-Horizon.txt"
cp "$root/usr/share/doc/horizon-laucher-2/LICENSES-IMPORTS" "$rpm_top/SOURCES/LICENSES-IMPORTS"
cp "$root/usr/share/doc/horizon-laucher-2/THIRD_PARTY_NOTICES.md" "$rpm_top/SOURCES/THIRD_PARTY_NOTICES.md"
cat > "$rpm_top/SPECS/horizon-laucher-2.spec" <<SPEC
Name:           horizon-laucher-2
Version:        $version
Release:        1
Summary:        Horizon Laucher 2 desktop game launcher
License:        PolyForm Shield 1.0.0 with Starling Additional Terms 1.0; embedded components retain their own licences
BuildArch:      x86_64
AutoReqProv:    yes

%description
A desktop launcher for preparing and starting Horizon game builds.

%prep

%build

%install
install -D -m 0755 %{_sourcedir}/horizon-laucher-2 %{buildroot}/usr/bin/horizon-laucher-2
install -D -m 0644 %{_sourcedir}/horizon-laucher-2.desktop %{buildroot}/usr/share/applications/horizon-laucher-2.desktop
install -D -m 0644 %{_sourcedir}/LICENSE %{buildroot}/usr/share/doc/horizon-laucher-2/LICENSE
install -D -m 0644 %{_sourcedir}/MIT-Horizon.txt %{buildroot}/usr/share/doc/horizon-laucher-2/MIT-Horizon.txt
install -D -m 0644 %{_sourcedir}/LICENSES-IMPORTS %{buildroot}/usr/share/doc/horizon-laucher-2/LICENSES-IMPORTS
install -D -m 0644 %{_sourcedir}/THIRD_PARTY_NOTICES.md %{buildroot}/usr/share/doc/horizon-laucher-2/THIRD_PARTY_NOTICES.md
mkdir -p %{buildroot}/usr/share/icons/hicolor
cp -a %{_sourcedir}/icons/. %{buildroot}/usr/share/icons/hicolor/

%files
/usr/bin/horizon-laucher-2
/usr/share/applications/horizon-laucher-2.desktop
/usr/share/icons/hicolor/*/apps/horizon.png
/usr/share/icons/hicolor/scalable/apps/horizon.svg
%license /usr/share/doc/horizon-laucher-2/LICENSE
%doc /usr/share/doc/horizon-laucher-2/MIT-Horizon.txt
%doc /usr/share/doc/horizon-laucher-2/LICENSES-IMPORTS
%doc /usr/share/doc/horizon-laucher-2/THIRD_PARTY_NOTICES.md
SPEC
rpmbuild --define "_topdir $rpm_top" -bb "$rpm_top/SPECS/horizon-laucher-2.spec" >/dev/null
rpm_file=$(find "$rpm_top/RPMS" -type f -name 'horizon-laucher-2-*.x86_64.rpm' -print -quit)
[[ -n "$rpm_file" && -s "$rpm_file" ]] || { echo "rpmbuild did not produce the x86_64 package" >&2; exit 1; }
cp "$rpm_file" "$out/Horizon-Laucher-2-PC-Fedora-${version}-1.x86_64.rpm"

for package in "$out/Horizon-Laucher-2-PC-Ubuntu_${version}_amd64.deb" "$out/Horizon-Laucher-2-PC-Fedora-${version}-1.x86_64.rpm"; do
  sha256sum "$package" > "$package.sha256"
  file "$package"
done
