"""Extensiones de WannaCry (178) que Stockholm debe respetar.

Lista de extensiones de WannaCry (`wannacry_extensions.txt`): extraida del
gist de @xpn y contrastada con el blog de Microsoft Security (2017-05-12).
Solo se cifran ficheros cuya extension este aqui; cualquier otra se deja tal cual.
"""

EXTENSIONS = frozenset({
    ".123", ".3dm", ".3ds", ".3g2", ".3gp", ".602", ".7z", ".accdb",
    ".aes", ".ai", ".arc", ".asc", ".asf", ".asm", ".asp", ".avi",
    ".backup", ".bak", ".bat", ".bmp", ".brd", ".bz2", ".c", ".cgm",
    ".class", ".cmd", ".cpp", ".crt", ".cs", ".csr", ".csv", ".db",
    ".dbf", ".dch", ".der", ".dif", ".dip", ".djvu", ".doc", ".docb",
    ".docm", ".docx", ".dot", ".dotm", ".dotx", ".dwg", ".edb", ".eml",
    ".fla", ".flv", ".frm", ".gif", ".gpg", ".gz", ".h", ".hwp",
    ".ibd", ".iso", ".jar", ".java", ".jpeg", ".jpg", ".js", ".jsp",
    ".key", ".lay", ".lay6", ".ldf", ".m3u", ".m4u", ".max", ".mdb",
    ".mdf", ".mid", ".mkv", ".mml", ".mov", ".mp3", ".mp4", ".mpeg",
    ".mpg", ".msg", ".myd", ".myi", ".nef", ".odb", ".odg", ".odp",
    ".ods", ".odt", ".onetoc2", ".ost", ".otg", ".otp", ".ots", ".ott",
    ".p12", ".paq", ".pas", ".pdf", ".pem", ".pfx", ".php", ".pl",
    ".png", ".pot", ".potm", ".potx", ".ppam", ".pps", ".ppsm", ".ppsx",
    ".ppt", ".pptm", ".pptx", ".ps1", ".psd", ".pst", ".rar", ".raw",
    ".rb", ".rtf", ".sch", ".sh", ".sldm", ".sldx", ".slk", ".sln",
    ".snt", ".sql", ".sqlite3", ".sqlitedb", ".stc", ".std", ".sti", ".stw",
    ".suo", ".svg", ".swf", ".sxc", ".sxd", ".sxi", ".sxm", ".sxw",
    ".tar", ".tbk", ".tgz", ".tif", ".tiff", ".txt", ".uop", ".uot",
    ".vb", ".vbs", ".vcd", ".vdi", ".vmdk", ".vmx", ".vob", ".vsd",
    ".vsdx", ".wav", ".wb2", ".wk1", ".wks", ".wma", ".wmv", ".xlc",
    ".xlm", ".xls", ".xlsb", ".xlsm", ".xlsx", ".xlt", ".xltm", ".xltx",
    ".xlw", ".zip",
})


def is_affected(name):
    """True si `name` tiene una extension de la lista (sin distinguir mayusculas)."""
    if "." not in name:
        return False
    return ("." + name.rsplit(".", 1)[1].lower()) in EXTENSIONS
