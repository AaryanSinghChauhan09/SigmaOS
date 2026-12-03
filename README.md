# SigmaOS — Sovereign Operating System

SigmaOS is an Arch-derived operating system distribution: it uses the stock
Arch Linux kernel, userspace, repositories, and `pacman`/`libalpm` package
authority. SigmaOS adds a curated desktop environment, installer, recovery
utilities, and a separately governed overlay repository.

## Product contract

- **Base:** official Arch Linux packages and repositories.
- **Package authority:** `pacman`/`libalpm` for host system packages.
- **SigmaOS packages:** only `sigmaos-*` additions published through the
  signed `repo.sigmaos` overlay; Arch package names are not shadowed.
- **Bootable image:** produced by [`SigmaOS-ISO`](https://github.com/AaryanSinghChauhan09/SigmaOS-ISO).
- **Experimental tracks:** `sigpkg` and the custom microkernel are research
  components and are not the host package authority or the shipped kernel.

## Repository map

| Repository | Responsibility |
|---|---|
| [`SigmaOS`](https://github.com/AaryanSinghChauhan09/SigmaOS) | Component registry, fleet coordination, templates, and project documentation index. |
| [`SigmaOS-ISO`](https://github.com/AaryanSinghChauhan09/SigmaOS-ISO) | Archiso profile, live ISO build, installer payload, QEMU/firmware boot tests, and rolling ISO releases. |
| [`SigmaOS-repo`](https://github.com/AaryanSinghChauhan09/SigmaOS-repo) | Signed `repo.sigmaos` pacman overlay, PKGBUILDs, repository database, and release signing pipeline. |
| `SigmaOS-*` components | Modular Rust/shell components registered in `COMPONENTS.toml`. |

## Quick start

Build or validate the live ISO from the ISO repository:

```bash
git clone https://github.com/AaryanSinghChauhan09/SigmaOS-ISO.git
cd SigmaOS-ISO
scripts/build_archiso.sh --validate-only
scripts/build_archiso.sh --docker    # Docker on a Linux host
# sudo scripts/build_archiso.sh --native   # on Arch Linux
```

Download the current rolling ISO from
[`SigmaOS-ISO` releases](https://github.com/AaryanSinghChauhan09/SigmaOS-ISO/releases).

Inspect or operate the component fleet from this repository:

```bash
git clone https://github.com/AaryanSinghChauhan09/SigmaOS.git
cd SigmaOS
./scripts/sigma_hub.sh list status
make verify
```

## Support boundary

The current shipping target is x86_64 with BIOS and UEFI boot paths tested in
QEMU by `SigmaOS-ISO` CI. Secure Boot has a signed ISO variant and enrolment
certificate, but enforcement on physical hardware remains experimental.
Installer end-to-end installation, snapshot rollback, and NVIDIA support are
also experimental until their CI/hardware evidence is published.

## License

GPL-3.0-or-later. See the repository `LICENSE` file and each component's
`COMPONENT.toml` for component-level metadata.
