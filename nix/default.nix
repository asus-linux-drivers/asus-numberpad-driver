{ lib
, python313Packages
, pkgs
, waylandSupport ? false
, x11Support ? true
}:

let
  # Define the Python packages required
  pythonPackages = pkgs.python313.withPackages (ps: with ps;
    [
      numpy
      libevdev
      pyinotify
      pyasyncore
      xkbcommon
      systemd-python
    ]
    ++ lib.optionals x11Support [
      xlib
      xcffib
    ]
    ++ lib.optionals waylandSupport [
      pywayland
    ]
  );

  # Add backwards compatibility on packages name changes
  compat = import ./compat.nix { inherit pkgs; };
in
python313Packages.buildPythonPackage {
  pname = "asus-numberpad-driver";
  version = "7.4.0";
  src = lib.cleanSource ../.;

  format = "other";

  propagatedBuildInputs = with pkgs; [
    ibus.out
    libevdev
    curl.out
    compat.xinput
    i2c-tools
    libxml2.out
    libxkbcommon.out
    libgcc
    gcc
    pythonPackages # Python dependencies already include python313
  ];

  doCheck = false;
  dontCheckPythonMetadata = true;

  # Skip build and just focus on copying files, no setuptools required
  buildPhase = ''
    echo "Skipping build phase since there's no setup.py"
  '';

  # Install files for driver and layouts
  installPhase = ''
    mkdir -p $out/share/asus-numberpad-driver

    # Copy the driver script
    install -Dm755 numberpad.py $out/share/asus-numberpad-driver/numberpad.py

    # Copy the layout detection and its tables
    install -Dm644 -t $out/share/asus-numberpad-driver layout_detection.py laptop_numberpad_layouts laptop_touchpad_numberpad_layouts.csv

    # Copy layouts directory if it exists, and remove __pycache__ if present
    if [ -d layouts ]; then
      cp -r layouts $out/share/asus-numberpad-driver/
      rm -rf $out/share/asus-numberpad-driver/layouts/__pycache__
    fi
  '';

  meta = {
    homepage = "https://github.com/asus-linux-drivers/asus-numberpad-driver";
    description = "Linux driver for NumberPad(2.0) on Asus laptops.";
    license = lib.licenses.gpl2;
    platforms = lib.platforms.linux;
    maintainers = with lib.maintainers; [asus-linux-drivers];
    mainProgram = "numberpad.py";
  };
}
