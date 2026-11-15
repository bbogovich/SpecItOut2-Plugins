# Multi-stage build: publish with the SDK image, run on the chiseled (distroless-style) ASP.NET image,
# which has no shell or package manager and runs as the non-root `app` user. Pin both images by digest
# before the first release: replace <pin> with the digest from `docker buildx imagetools inspect <image>`.
FROM mcr.microsoft.com/dotnet/sdk:10.0@sha256:<pin> AS build
WORKDIR /src
COPY global.json Directory.Build.props Directory.Packages.props ./
COPY src/{{ident}}/{{ident}}.csproj src/{{ident}}/packages.lock.json src/{{ident}}/
RUN dotnet restore src/{{ident}}/{{ident}}.csproj --locked-mode
COPY src ./src
RUN dotnet publish src/{{ident}}/{{ident}}.csproj -c Release --no-restore -o /app

FROM mcr.microsoft.com/dotnet/aspnet:10.0-noble-chiseled@sha256:<pin>
WORKDIR /app
COPY --from=build /app ./
USER app
ENV ASPNETCORE_URLS=http://0.0.0.0:8080
EXPOSE 8080
# Run with a read-only root filesystem: `read_only: true` in compose.yaml.
ENTRYPOINT ["dotnet", "{{ident}}.dll"]
