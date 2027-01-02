#!/bin/sh
# Baut die C#-Programme aus csharp/ (Benchmarks Game "C# naot") mit Native AOT.
# Die notes nennen .NET SDK 9.0.100 und net9.0; hier ist .NET SDK 11.0.101 installiert, daher net11.0.
set -e
cd "$(dirname "$0")/../.."
DOTNET="${DOTNET:-/usr/bin/dotnet}"
mkdir -p build/csharp build/csharp_proj
build() {
  name=$1; src=$2
  echo "== $name"
  d="build/csharp_proj/$name"
  rm -rf "$d"; mkdir -p "$d"
  cp "sources/csharp/$src" "$d/Program.cs"
  # knucleotide nutzt DictionarySlim aus Microsoft.Experimental.Collections (nicht mehr im SDK enthalten).
  [ "$name" = knucleotide ] && cp sources/support/csharp/*.cs "$d/"
  cat > "$d/program.csproj" <<'EOF'
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup>
    <OutputType>Exe</OutputType>
    <TargetFramework>net11.0</TargetFramework>
    <ImplicitUsings>enable</ImplicitUsings>
    <Nullable>enable</Nullable>
    <AllowUnsafeBlocks>true</AllowUnsafeBlocks>
    <ServerGarbageCollection>true</ServerGarbageCollection>
    <ConcurrentGarbageCollection>true</ConcurrentGarbageCollection>
    <PublishAot>true</PublishAot>
    <OptimizationPreference>Speed</OptimizationPreference>
    <IlcInstructionSet>native</IlcInstructionSet>
  </PropertyGroup>
</Project>
EOF
  (cd "$d" && "$DOTNET" publish -r linux-x64 -c Release -o out >/dev/null 2>&1) || { echo "FAIL $name"; (cd "$d" && "$DOTNET" publish -r linux-x64 -c Release -o out 2>&1 | tail -15); exit 1; }
  cp "$d/out/program" "build/csharp/$name"
}
build binarytrees   binarytrees.cs
build fannkuchredux fannkuchredux.cs
build fasta         fasta.cs
build knucleotide   knucleotide.cs
build mandelbrot    mandelbrot.cs
build nbody         nbody.cs
build pidigits      pidigits.cs
build regexredux    regexredux.cs
build revcomp       revcomp.cs
build spectralnorm  spectralnorm.cs
