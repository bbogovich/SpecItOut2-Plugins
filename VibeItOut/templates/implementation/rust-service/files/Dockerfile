# Multi-stage build: compile in the Rust image, run from distroless as a non-root user.
# Pin both base images by digest before the first release: replace <pin> with the digest from
# `docker buildx imagetools inspect <image>` (and let a bot such as Renovate update it).
FROM rust:1.100-slim@sha256:<pin> AS build
WORKDIR /src
COPY Cargo.toml Cargo.lock ./
COPY src ./src
RUN cargo build --release --locked && cp target/release/{{lower}} /{{lower}}

FROM gcr.io/distroless/cc-debian13:nonroot@sha256:<pin>
COPY --from=build /{{lower}} /{{lower}}
USER nonroot:nonroot
ENV {{env}}_ADDR=0.0.0.0:8080
EXPOSE 8080
# Run with a read-only root filesystem: `read_only: true` in compose.yaml.
ENTRYPOINT ["/{{lower}}"]
