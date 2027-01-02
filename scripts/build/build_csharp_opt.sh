#!/bin/sh
# Baut die optimierten C#-Programme aus csharp_opt/ mit Native AOT.
# Wie build_csharp.sh, aber Workstation-GC ohne Hintergrund-GC und ohne ICU.
set -e
cd "$(dirname "$0")/../.."
DOTNET="${DOTNET:-/usr/bin/dotnet}"
mkdir -p build/csharp_opt build/csharp_opt_proj
for name in binarytrees fannkuchredux fasta knucleotide mandelbrot nbody pidigits regexredux revcomp spectralnorm; do
  echo "== $name"
  d="build/csharp_opt_proj/$name"
  rm -rf "$d"; mkdir -p "$d"
  cp "sources/csharp_opt/$name.cs" "$d/Program.cs"
  cat > "$d/program.csproj" <<'EOF'
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net11.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <AllowUnsafeBlocks>true</AllowUnsafeBlocks>
    <ServerGarbageCollection>false</ServerGarbageCollection>
    <ConcurrentGarbageCollection>false</ConcurrentGarbageCollection>
    <PublishAot>true</PublishAot>
    <OptimizationPreference>Speed</OptimizationPreference>
    <IlcInstructionSet>native</IlcInstructionSet>
    <InvariantGlobalization>true</InvariantGlobalization>
  </PropertyGroup>
</Project>
EOF
  (cd "$d" && "$DOTNET" publish -r linux-x64 -c Release -o out > build.log 2>&1) || { echo "FAIL $name"; grep -E 'error' "$d/build.log" | head -20; continue; }
  cp "$d/out/program" "build/csharp_opt/$name"
done
