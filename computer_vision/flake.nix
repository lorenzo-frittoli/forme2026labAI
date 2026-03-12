{
  description = "OpenCV Video Processor Environment";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  };

  outputs = {
    self,
    nixpkgs,
  }: let
    supportedSystems = ["x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin"];
    forAllSystems = nixpkgs.lib.genAttrs supportedSystems;
  in {
    devShells = forAllSystems (
      system: let
        pkgs = import nixpkgs {inherit system;};

        # Create a custom Python environment with our required packages
        pythonEnv = pkgs.python3.withPackages (ps:
          with ps; [
            opencv4Full
            numpy
          ]);
      in {
        default = pkgs.mkShell {
          packages = [
            pythonEnv
          ];

          # Crucial for Linux: Expose graphical libraries so cv2.imshow() doesn't crash
          LD_LIBRARY_PATH = pkgs.lib.makeLibraryPath (with pkgs; [
            libGL
            glib
          ]);

          shellHook = ''
            echo "🎥 OpenCV Video Processing Environment Loaded"
            echo "Run your script with: python3 processor.py <video.mp4>"
          '';
        };
      }
    );

    # Optional: Package it as an executable app you can run directly with `nix run`
    packages = forAllSystems (
      system: let
        pkgs = import nixpkgs {inherit system;};
        pythonEnv = pkgs.python3.withPackages (ps:
          with ps; [
            opencv4
            numpy
          ]);
      in {
        default = pkgs.writeShellApplication {
          name = "cv-processor";
          runtimeInputs = [pythonEnv];
          text = ''
            # Replace 'processor.py' if your script is named differently
            python3 ${./processor.py} "$@"
          '';
        };
      }
    );

    apps = forAllSystems (system: {
      default = {
        type = "app";
        program = "${self.packages.${system}.default}/bin/cv-processor";
      };
    });
  };
}
