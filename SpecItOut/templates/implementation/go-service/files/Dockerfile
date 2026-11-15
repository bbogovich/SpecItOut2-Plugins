# Multi-stage build: a static binary on distroless, non-root. Pin both base images by digest before
# the first release: replace <pin> with the digest from `docker buildx imagetools inspect <image>`.
FROM golang:1.27@sha256:<pin> AS build
WORKDIR /src
COPY go.mod ./
COPY cmd ./cmd
COPY internal ./internal
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /out/{{lower}} ./cmd/{{lower}}

FROM gcr.io/distroless/static-debian13:nonroot@sha256:<pin>
COPY --from=build /out/{{lower}} /{{lower}}
USER nonroot:nonroot
ENV {{env}}_ADDR=0.0.0.0:8080
EXPOSE 8080
# Run with a read-only root filesystem: `read_only: true` in compose.yaml.
ENTRYPOINT ["/{{lower}}"]
