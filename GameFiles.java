package io.github.pocketnative;

import android.database.Cursor;
import android.database.MatrixCursor;
import android.os.CancellationSignal;
import android.os.ParcelFileDescriptor;
import android.provider.DocumentsContract.Document;
import android.provider.DocumentsContract.Root;
import android.provider.DocumentsProvider;
import android.webkit.MimeTypeMap;
import java.io.File;
import java.io.FileNotFoundException;
import java.io.IOException;

/** Puts R3Decomps' own folder in the Files app, the way Dolphin does. */
public final class GameFiles extends DocumentsProvider {
    private static final String[] ROOT = {Root.COLUMN_ROOT_ID, Root.COLUMN_DOCUMENT_ID, Root.COLUMN_TITLE,
            Root.COLUMN_ICON, Root.COLUMN_FLAGS};
    private static final String[] DOC = {Document.COLUMN_DOCUMENT_ID, Document.COLUMN_DISPLAY_NAME,
            Document.COLUMN_MIME_TYPE, Document.COLUMN_SIZE, Document.COLUMN_LAST_MODIFIED, Document.COLUMN_FLAGS};

    @Override
    public boolean onCreate() {
        return true;
    }

    private File base() {
        return getContext().getExternalFilesDir(null);
    }

    /** ids are paths under the folder; nothing outside it is served. */
    private File file(String id) throws FileNotFoundException {
        File f = new File(base(), id.substring(1));
        try {
            String top = base().getCanonicalPath(), real = f.getCanonicalPath();
            if (real.equals(top) || real.startsWith(top + "/")) {
                return f;
            }
        } catch (IOException ignored) {
            // refused below
        }
        throw new FileNotFoundException(id);
    }

    @Override
    public Cursor queryRoots(String[] projection) {
        MatrixCursor c = new MatrixCursor(ROOT);
        c.addRow(new Object[] {"r3", "/", "R3Decomps", getContext().getApplicationInfo().icon,
                Root.FLAG_SUPPORTS_CREATE | Root.FLAG_LOCAL_ONLY});
        return c;
    }

    private void row(MatrixCursor c, String id, File f) {
        String name = id.equals("/") ? "R3Decomps" : f.getName();
        String type = f.isDirectory() ? Document.MIME_TYPE_DIR
                : MimeTypeMap.getSingleton().getMimeTypeFromExtension(name.substring(name.lastIndexOf('.') + 1));
        int flags = f.isDirectory() ? Document.FLAG_DIR_SUPPORTS_CREATE : Document.FLAG_SUPPORTS_WRITE;
        if (!id.equals("/")) {
            flags |= Document.FLAG_SUPPORTS_DELETE;
        }
        c.addRow(new Object[] {id, name, type == null ? "application/octet-stream" : type, f.length(), f.lastModified(), flags});
    }

    private static String child(String parent, String name) {
        return parent.equals("/") ? "/" + name : parent + "/" + name;
    }

    @Override
    public Cursor queryDocument(String id, String[] projection) throws FileNotFoundException {
        MatrixCursor c = new MatrixCursor(DOC);
        row(c, id, file(id));
        return c;
    }

    @Override
    public Cursor queryChildDocuments(String parent, String[] projection, String sort) throws FileNotFoundException {
        MatrixCursor c = new MatrixCursor(DOC);
        File[] files = file(parent).listFiles();
        for (File f : files == null ? new File[0] : files) {
            row(c, child(parent, f.getName()), f);
        }
        return c;
    }

    @Override
    public boolean isChildDocument(String parent, String id) {
        return parent.equals("/") || id.startsWith(parent + "/");
    }

    @Override
    public ParcelFileDescriptor openDocument(String id, String mode, CancellationSignal signal) throws FileNotFoundException {
        return ParcelFileDescriptor.open(file(id), ParcelFileDescriptor.parseMode(mode));
    }

    @Override
    public String createDocument(String parent, String type, String name) throws FileNotFoundException {
        String id = child(parent, name.replace('/', '_'));
        File f = file(id);
        try {
            if (Document.MIME_TYPE_DIR.equals(type) ? !f.mkdir() : !f.createNewFile()) {
                throw new FileNotFoundException("already there: " + name);
            }
        } catch (IOException e) {
            throw new FileNotFoundException(e.getMessage());
        }
        return id;
    }

    @Override
    public void deleteDocument(String id) throws FileNotFoundException {
        if (id.equals("/")) {
            throw new FileNotFoundException(id);
        }
        Launcher.deleteAll(file(id));
    }
}
