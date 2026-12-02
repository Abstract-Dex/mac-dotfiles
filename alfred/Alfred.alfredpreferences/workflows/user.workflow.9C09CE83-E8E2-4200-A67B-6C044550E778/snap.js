function run(argv) {
  const action = String((argv && argv[0]) || "").trim().toLowerCase();
  const known = new Set([
    "almost", "almostmaximize", "maximize", "max", "fullscreen",
    "left", "right", "top", "bottom", "center",
    "nextdisplay", "next", "prevdisplay", "prev", "previousdisplay",
  ]);
  if (!known.has(action)) {
    return JSON.stringify({ items: menuItems() });
  }
  applyAction(action);
  return "";
}

function menuItems() {
  const items = [
    ["almost", "Almost Maximize", "Inset the front window from the screen edges  (⌥\\)"],
    ["maximize", "Maximize", "Fill the visible screen  (⌥↩)"],
    ["fullscreen", "Toggle Fullscreen", "macOS native full screen  (⌥F)"],
    ["left", "Left Half", "Snap to the left half of the screen"],
    ["right", "Right Half", "Snap to the right half of the screen"],
    ["top", "Top Half", "Snap to the top half of the screen"],
    ["bottom", "Bottom Half", "Snap to the bottom half of the screen"],
    ["center", "Center", "Center the window on the screen"],
    ["nextdisplay", "Next Display", "Move the window to the next display"],
    ["prevdisplay", "Previous Display", "Move the window to the previous display"],
  ];
  return items.map(([arg, title, subtitle]) => ({
    uid: arg,
    title: title,
    subtitle: subtitle,
    arg: arg,
    autocomplete: title,
    valid: true,
  }));
}

function applyAction(action) {
  ObjC.import("AppKit");
  ObjC.import("CoreGraphics");

  const target = frontWindowInfo();
  if (!target) {
    throw new Error("No resizable window found");
  }

  maybeFloatAerospace(target);

  if (action === "fullscreen") {
    toggleFullscreen(target);
    return;
  }

  const frame = visibleFrameForWindow(target.bounds);
  const screens = quartzVisibleFrames();
  const idx = screenIndex(screens, frame);
  const gap = 0;
  const almostPad = Math.max(32, Math.round(Math.min(frame.w, frame.h) * 0.06));

  let dest = null;
  switch (action) {
    case "almost":
    case "almostmaximize":
      dest = inset(frame, almostPad);
      break;
    case "maximize":
    case "max":
      dest = inset(frame, gap);
      break;
    case "left":
      dest = { x: frame.x, y: frame.y, w: Math.floor(frame.w / 2), h: frame.h };
      break;
    case "right":
      dest = {
        x: frame.x + Math.floor(frame.w / 2),
        y: frame.y,
        w: Math.ceil(frame.w / 2),
        h: frame.h,
      };
      break;
    case "top":
      dest = { x: frame.x, y: frame.y, w: frame.w, h: Math.floor(frame.h / 2) };
      break;
    case "bottom":
      dest = {
        x: frame.x,
        y: frame.y + Math.floor(frame.h / 2),
        w: frame.w,
        h: Math.ceil(frame.h / 2),
      };
      break;
    case "center": {
      const w = Math.round(frame.w * 0.7);
      const h = Math.round(frame.h * 0.7);
      dest = {
        x: frame.x + Math.round((frame.w - w) / 2),
        y: frame.y + Math.round((frame.h - h) / 2),
        w: w,
        h: h,
      };
      break;
    }
    case "nextdisplay":
    case "next":
      dest = moveToScreen(target.bounds, screens, 1);
      break;
    case "prevdisplay":
    case "prev":
    case "previousdisplay":
      dest = moveToScreen(target.bounds, screens, -1);
      break;
    default:
      throw new Error("Unknown window action: " + action);
  }

  setWindowBounds(target, dest);
}

function inset(frame, pad) {
  return {
    x: frame.x + pad,
    y: frame.y + pad,
    w: Math.max(200, frame.w - pad * 2),
    h: Math.max(200, frame.h - pad * 2),
  };
}

function quartzVisibleFrames() {
  const primaryH = $.NSScreen.mainScreen.frame.size.height;
  const screens = $.NSScreen.screens.js;
  return screens.map((s) => {
    const vf = s.visibleFrame;
    return {
      x: vf.origin.x,
      y: primaryH - vf.origin.y - vf.size.height,
      w: vf.size.width,
      h: vf.size.height,
    };
  });
}

function visibleFrameForWindow(bounds) {
  const screens = quartzVisibleFrames();
  const cx = bounds.x + bounds.w / 2;
  const cy = bounds.y + bounds.h / 2;
  for (const s of screens) {
    if (cx >= s.x && cx <= s.x + s.w && cy >= s.y && cy <= s.y + s.h) return s;
  }
  return screens[0];
}

function screenIndex(screens, frame) {
  for (let i = 0; i < screens.length; i++) {
    if (Math.abs(screens[i].x - frame.x) < 2 && Math.abs(screens[i].y - frame.y) < 2) return i;
  }
  const cx = frame.x + frame.w / 2;
  const cy = frame.y + frame.h / 2;
  for (let i = 0; i < screens.length; i++) {
    const s = screens[i];
    if (cx >= s.x && cx <= s.x + s.w && cy >= s.y && cy <= s.y + s.h) return i;
  }
  return 0;
}

function moveToScreen(bounds, screens, dir) {
  if (!screens.length) return bounds;
  const current = visibleFrameForWindow(bounds);
  const idx = screenIndex(screens, current);
  const next = screens[(idx + dir + screens.length) % screens.length];
  // Preserve relative size and position, clamped to the destination.
  const relX = (bounds.x - current.x) / current.w;
  const relY = (bounds.y - current.y) / current.h;
  const relW = bounds.w / current.w;
  const relH = bounds.h / current.h;
  const w = Math.min(next.w, Math.max(200, Math.round(relW * next.w)));
  const h = Math.min(next.h, Math.max(200, Math.round(relH * next.h)));
  const x = Math.round(next.x + relX * next.w);
  const y = Math.round(next.y + relY * next.h);
  return {
    x: Math.min(Math.max(next.x, x), next.x + next.w - w),
    y: Math.min(Math.max(next.y, y), next.y + next.h - h),
    w: w,
    h: h,
  };
}

function frontWindowInfo() {
  const opts =
    $.kCGWindowListOptionOnScreenOnly | $.kCGWindowListExcludeDesktopElements;
  const list = ObjC.deepUnwrap($.CGWindowListCopyWindowInfo(opts, $.kCGNullWindowID)) || [];
  const skip = /^(Alfred|Alfred \d|Alfred Preferences|Window Server|Dock|Control Center|Control Strip|Notification Cent(er|re)|SystemUIServer|Wallpaper|Spotlight|Loginwindow|Item-0|Wi-Fi|BentoBox|WindowManager)$/i;
  for (const w of list) {
    const layer = w.kCGWindowLayer;
    const owner = w.kCGWindowOwnerName || "";
    const b = w.kCGWindowBounds || {};
    const width = b.Width || 0;
    const height = b.Height || 0;
    if (layer !== 0) continue;
    if (width < 60 || height < 40) continue;
    if (skip.test(owner) || /alfred/i.test(owner)) continue;
    return {
      pid: w.kCGWindowOwnerPID,
      number: w.kCGWindowNumber,
      owner: owner,
      title: w.kCGWindowName || "",
      bounds: { x: b.X || 0, y: b.Y || 0, w: width, h: height },
    };
  }
  return null;
}

function getSEWindow(target) {
  const se = Application("System Events");
  const procs = se.applicationProcesses.whose({ unixId: target.pid });
  if (!procs.length) throw new Error("Process not found: " + target.owner);
  const proc = procs[0];
  const wins = proc.windows();
  if (!wins.length) throw new Error("No windows in " + target.owner);
  if (target.title) {
    for (const win of wins) {
      try {
        if (win.name() === target.title) return win;
      } catch (e) {}
    }
  }
  return wins[0];
}

function setWindowBounds(target, dest) {
  const win = getSEWindow(target);
  // Exit native fullscreen if we are resizing.
  try {
    const attrs = win.attributes.whose({ name: "AXFullScreen" });
    if (attrs.length && attrs[0].value()) {
      attrs[0].value = false;
      delay(0.35);
    }
  } catch (e) {}
  win.position = [dest.x, dest.y];
  win.size = [dest.w, dest.h];
  win.position = [dest.x, dest.y];
  win.size = [dest.w, dest.h];
}

function toggleFullscreen(target) {
  const win = getSEWindow(target);
  try {
    const attrs = win.attributes.whose({ name: "AXFullScreen" });
    if (attrs.length) {
      attrs[0].value = !attrs[0].value();
      return;
    }
  } catch (e) {}
  // Fallback: standard macOS shortcut, targeted via System Events.
  const se = Application("System Events");
  const procs = se.applicationProcesses.whose({ unixId: target.pid });
  if (procs.length) {
    procs[0].frontmost = true;
    delay(0.1);
  }
  se.keystroke("f", { using: ["command down", "control down"] });
}

function maybeFloatAerospace(target) {
  const bin = aerospaceBin();
  if (!bin) return;
  try {
    // Prefer targeting the exact window; fall back to a global float.
    const listed = shellOutput(bin, ["list-windows", "--all", "--format", "%{window-id}|%{app-pid}"]);
    let windowId = null;
    for (const line of listed.split("\n")) {
      const parts = line.trim().split("|");
      if (parts.length === 2 && Number(parts[1]) === Number(target.pid)) {
        windowId = parts[0];
        break;
      }
    }
    if (windowId) {
      shellOutput(bin, ["layout", "floating", "--window-id", String(windowId)]);
    } else {
      shellOutput(bin, ["layout", "floating"]);
    }
  } catch (e) {}
}

function aerospaceBin() {
  const candidates = [
    "/opt/homebrew/bin/aerospace",
    "/usr/local/bin/aerospace",
  ];
  const app = $.NSFileManager.defaultManager;
  for (const c of candidates) {
    if (app.fileExistsAtPath(c)) return c;
  }
  return null;
}

function shellOutput(path, args) {
  const task = $.NSTask.alloc.init;
  task.launchPath = path;
  task.arguments = args;
  const pipe = $.NSPipe.pipe;
  task.standardOutput = pipe;
  task.standardError = pipe;
  task.launch;
  task.waitUntilExit;
  const data = pipe.fileHandleForReading.readDataToEndOfFile;
  return ObjC.unwrap($.NSString.alloc.initWithDataEncoding(data, $.NSUTF8StringEncoding)) || "";
}
