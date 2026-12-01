{
  description = "hugo-take-theme - Hugo theme for takeokunn.org";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";
    flake-utils.url = "github:numtide/flake-utils";
  };

  outputs =
    {
      self,
      nixpkgs,
      flake-utils,
    }:
    flake-utils.lib.eachDefaultSystem (
      system:
      let
        pkgs = import nixpkgs { inherit system; };
      in
      {
        devShells.default = pkgs.mkShell {
          packages = with pkgs; [
            hugo
            dart-sass
            nodejs_24
          ];
        };

        packages = {
          # The theme itself, consumable as `themesDir` input by other flakes
          default = pkgs.stdenvNoCC.mkDerivation {
            name = "hugo-take-theme";
            src = self;
            dontBuild = true;
            installPhase = ''
              mkdir -p $out
              cp -r assets i18n layouts static theme.toml LICENSE $out/
            '';
          };

          # Rendered exampleSite - doubles as a template regression test
          example-site = pkgs.stdenvNoCC.mkDerivation {
            name = "hugo-take-theme-example-site";
            src = self;
            nativeBuildInputs = [
              pkgs.hugo
              pkgs.dart-sass
            ];
            buildPhase = ''
              export HUGO_CACHEDIR="$TMPDIR/hugo-cache"
              mkdir -p "$TMPDIR/themes"
              ln -s "$PWD" "$TMPDIR/themes/hugo-take-theme"
              cd exampleSite
              hugo --themesDir "$TMPDIR/themes" --theme hugo-take-theme --destination "$out" --printPathWarnings
            '';
            dontInstall = true;
          };
        };

        checks = {
          example-site = self.packages.${system}.example-site;

          # SEO output of the rendered exampleSite: JSON-LD, canonical, robots, sitemap
          seo =
            pkgs.runCommand "hugo-take-theme-seo-check"
              {
                nativeBuildInputs = [ pkgs.python3 ];
              }
              ''
                python3 -I ${./scripts/seo/check.py} ${self.packages.${system}.example-site} https://example.com/
                touch $out
              '';

          # Internal links and fragments of the rendered exampleSite. /graph/ is excluded:
          # the blog serves it from org-roam-ui outside Hugo, so the exampleSite has no such page.
          links =
            pkgs.runCommand "hugo-take-theme-link-check"
              {
                nativeBuildInputs = [ pkgs.lychee ];
                # lychee builds its HTTP client even with --offline and aborts without CA roots
                SSL_CERT_FILE = "${pkgs.cacert}/etc/ssl/certs/ca-bundle.crt";
              }
              ''
                site=${self.packages.${system}.example-site}
                lychee --offline --no-progress --include-fragments --index-files index.html \
                  --root-dir "$site" --exclude '/graph/?$' "$site/**/*.html"
                touch $out
              '';
        };
      }
    );
}
