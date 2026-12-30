package io.github.pocketnative;

import android.app.AlertDialog;
import android.app.Presentation;
import android.content.Intent;
import android.database.Cursor;
import android.graphics.BitmapFactory;
import android.graphics.Color;
import android.graphics.drawable.BitmapDrawable;
import android.graphics.drawable.GradientDrawable;
import android.hardware.display.DisplayManager;
import android.net.Uri;
import android.provider.OpenableColumns;
import android.view.Display;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.GridLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.io.File;
import java.util.ArrayList;
import java.util.List;

/** R3Decomps home: the cartridge on the top screen, the menu on the bottom one. */
final class Home {
    static final int PICK_ROM = 7301;
    private final Launcher app;
    private File game;
    private String rom;
    private boolean away;
    private LinearLayout top;
    private Presentation bottom;

    Home(Launcher app) {
        this.app = app;
    }

    void show() {
        hide();
        Display other = null;
        int own = app.getWindowManager().getDefaultDisplay().getDisplayId();
        for (Display d : app.getSystemService(DisplayManager.class).getDisplays(DisplayManager.DISPLAY_CATEGORY_PRESENTATION)) {
            if (d.getDisplayId() != own) {
                other = d;
            }
        }
        if (game == null || !game.isDirectory()) {
            game = rom == null && !app.games.isEmpty() ? app.games.get(0) : null;
        }
        top = column();
        if (other != null) {
            bottom = new Presentation(app, other);
            bottom.setCancelable(false);
            bottom.setContentView(menu(bottom.getContext()));
            bottom.show();
        }
        if (!away) {
            card();
            if (other == null) {
                top.addView(menu(app), new LinearLayout.LayoutParams(-1, 0, 2));
            }
            app.addContentView(top, new ViewGroup.LayoutParams(-1, -1));
        }
        if (away && other == null) {
            // one screen: a way back from the launcher's own pages
            Button back = new Button(app);
            back.setText("Home");
            back.setOnClickListener(v -> choose("Home"));
            top.addView(back);
            app.addContentView(top, new ViewGroup.LayoutParams(-2, -2));
            top.setBackgroundColor(Color.TRANSPARENT);
            top.setClickable(false);
        }
    }

    void hide() {
        if (top != null && top.getParent() != null) {
            ((ViewGroup) top.getParent()).removeView(top);
        }
        if (bottom != null) {
            bottom.dismiss();
            bottom = null;
        }
    }

    void picked(Uri uri) {
        rom = "New cartridge";
        try (Cursor c = app.getContentResolver().query(uri, null, null, null, null)) {
            if (c != null && c.moveToFirst()) {
                rom = c.getString(c.getColumnIndexOrThrow(OpenableColumns.DISPLAY_NAME));
            }
        }
        game = null;
        away = false;
    }

    private LinearLayout column() {
        LinearLayout v = new LinearLayout(app);
        v.setOrientation(LinearLayout.VERTICAL);
        v.setGravity(Gravity.CENTER);
        v.setBackgroundColor(Color.BLACK);
        v.setClickable(true);
        return v;
    }

    private void card() {
        ImageView icon = new ImageView(app);
        BitmapDrawable art = game == null ? null : new BitmapDrawable(app.getResources(),
                BitmapFactory.decodeFile(new File(game, "icon.png").getPath()));
        if (art != null && art.getBitmap() != null) {
            art.setFilterBitmap(false);
            icon.setImageDrawable(art);
        } else {
            icon.setBackgroundColor(0xFF2A2450);
        }
        int size = (int) (120 * app.getResources().getDisplayMetrics().density);
        top.addView(icon, new LinearLayout.LayoutParams(size, size));
        boolean compiled = compiled();
        top.addView(label(game != null ? app.name(game) : rom != null ? rom : "No cartridge", 22, Color.WHITE));
        if (game != null || rom != null) {
            top.addView(label(compiled ? "● Compiled" : game != null ? "● No build needed" : "○ Not compiled",
                    16, compiled ? 0xFF35E0D0 : 0xFFFF4FA3));
        }
    }

    private boolean compiled() {
        return game != null && !game.getName().equals("download-play") && !app.name(game).equals("Download Play");
    }

    private TextView label(String words, int size, int color) {
        TextView t = new TextView(app);
        t.setText(words);
        t.setTextSize(size);
        t.setTextColor(color);
        t.setGravity(Gravity.CENTER);
        t.setPadding(8, 12, 8, 0);
        return t;
    }

    private View menu(android.content.Context context) {
        GridLayout grid = new GridLayout(context);
        grid.setColumnCount(2);
        grid.setBackgroundColor(Color.BLACK);
        grid.setPadding(12, 12, 12, 12);
        List<String> items = new ArrayList<>();
        if (game != null) {
            items.add("Play");
        }
        items.add("Insert cartridge");
        items.add("Recompile");
        if (compiled()) {
            items.add("Texture packs");
            items.add("Mods");
            items.add("Extras");
            items.add("Save folder");
        }
        items.add("Settings");
        items.add("Pause / cancel build");
        if (away) {
            items.add("Home");
        }
        for (String item : items) {
            Button b = new Button(context);
            b.setText(item);
            b.setAllCaps(false);
            b.setTextSize(17);
            b.setTextColor(item.equals("Play") ? 0xFF14102B : Color.WHITE);
            GradientDrawable shape = new GradientDrawable();
            shape.setCornerRadius(18);
            shape.setColor(item.equals("Play") ? 0xFF35E0D0 : 0xFF2A2450);
            b.setBackground(shape);
            b.setOnClickListener(v -> choose(item));
            GridLayout.LayoutParams p = new GridLayout.LayoutParams(
                    GridLayout.spec(GridLayout.UNDEFINED, 1f), GridLayout.spec(GridLayout.UNDEFINED, 1f));
            p.width = 0;
            p.height = 0;
            p.setMargins(8, 8, 8, 8);
            grid.addView(b, p);
        }
        return grid;
    }

    private void choose(String item) {
        switch (item) {
            case "Pause / cancel build":
                stopBuild();
                return;
            case "Play":
                app.play(game);
                return;
            case "Insert cartridge":
                insert();
                return;
            case "Save folder":
                new AlertDialog.Builder(app).setTitle("Save folder")
                        .setMessage(new File(Folders.root(game), "saves/" + game.getName()).getPath())
                        .setPositiveButton("OK", null).show();
                return;
            case "Home":
                away = false;
                show();
                return;
            case "Texture packs":
                if (app.gameProcess() != 0) {
                    android.widget.Toast.makeText(app, "Close the game first", android.widget.Toast.LENGTH_LONG).show();
                    return;
                }
                app.prefs().edit().putString("textures_for", game.getPath()).apply();
                app.startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE), Launcher.IMPORT_TEXTURES);
                return;
            default:
                break;
        }
        away = true;
        show();
        if (item.equals("Recompile")) {
            app.buildGames();
        } else if (item.equals("Settings")) {
            app.showTab(Launcher.SETTINGS);
            app.showSettings(null);
        } else {
            app.showTab(Launcher.GAMES);
            app.showGame(game, null);
        }
    }

    private void stopBuild() {
        if (!app.busyBuilding()) {
            android.widget.Toast.makeText(app, "No build is running", android.widget.Toast.LENGTH_SHORT).show();
            return;
        }
        new AlertDialog.Builder(app).setTitle("Build in progress")
                .setMessage("Pause keeps the translated code, so building the same game again carries on from it. Cancel throws it away.")
                .setPositiveButton("Pause", (d, i) -> end(false))
                .setNegativeButton("Cancel build", (d, i) -> end(true))
                .setNeutralButton("Keep building", null).show();
    }

    private void end(boolean discard) {
        app.stopService(new Intent(app, Builder.class));
        for (android.app.ActivityManager.RunningAppProcessInfo p
                : app.getSystemService(android.app.ActivityManager.class).getRunningAppProcesses()) {
            if (p.processName.endsWith(":builder")) {
                android.os.Process.killProcess(p.pid);
            }
        }
        app.getSystemService(android.app.NotificationManager.class).cancelAll();
        if (discard) {
            Launcher.deleteAll(new File(app.getNoBackupFilesDir(), "build"));
        }
        app.recreate();
    }

    private void insert() {
        List<String> names = new ArrayList<>();
        for (File f : app.games) {
            names.add(app.name(f));
        }
        names.add("New ROM (.3ds, .cci, .cia)…");
        new AlertDialog.Builder(app).setTitle("Insert cartridge")
                .setItems(names.toArray(new String[0]), (d, i) -> {
                    if (i < app.games.size()) {
                        game = app.games.get(i);
                        rom = null;
                        away = false;
                        show();
                    } else {
                        app.startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT)
                                .addCategory(Intent.CATEGORY_OPENABLE).setType("*/*"), PICK_ROM);
                    }
                }).show();
    }
}
