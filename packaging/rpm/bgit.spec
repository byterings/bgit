Name:           bgit
Version:        %{pkg_version}
Release:        1%{?dist}
Summary:        Multi-Git identity manager
License:        MIT
URL:            https://bgitcli.com
Requires:       git
Source0:        bgit
Source1:        LICENSE
BuildArch:      %{_target_cpu}

%description
bgit helps developers manage multiple Git identities on one machine.

%prep

%build

%install
install -Dpm0755 %{SOURCE0} %{buildroot}%{_bindir}/bgit
install -Dpm0644 %{SOURCE1} %{buildroot}%{_datadir}/licenses/%{name}/LICENSE

%files
%{_bindir}/bgit
%license %{_datadir}/licenses/%{name}/LICENSE
