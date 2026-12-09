#include <sqlite3ext.h>

SQLITE_EXTENSION_INIT1

#ifdef _WIN32
#define SQLITEFTS_EXPORT __declspec(dllexport)
#else
#define SQLITEFTS_EXPORT __attribute__((visibility("default")))
#endif

SQLITEFTS_EXPORT int sqlite3_sqliteftsbridge_init(
    sqlite3 *db,
    char **pzErrMsg,
    const sqlite3_api_routines *pApi
) {
    (void)db;
    (void)pzErrMsg;
    SQLITE_EXTENSION_INIT2(pApi);
    return SQLITE_OK_LOAD_PERMANENTLY;
}

SQLITEFTS_EXPORT const char *sqlitefts_sqlite3_libversion(void) {
    return sqlite3_api->libversion();
}

SQLITEFTS_EXPORT void sqlitefts_sqlite3_result_text(
    sqlite3_context *ctx,
    const char *text,
    int n,
    void (*dtor)(void *)
) {
    sqlite3_api->result_text(ctx, text, n, dtor);
}

SQLITEFTS_EXPORT void sqlitefts_sqlite3_result_error_code(sqlite3_context *ctx, int code) {
    sqlite3_api->result_error_code(ctx, code);
}

SQLITEFTS_EXPORT void sqlitefts_sqlite3_result_error(sqlite3_context *ctx, const char *msg, int n) {
    sqlite3_api->result_error(ctx, msg, n);
}

SQLITEFTS_EXPORT const unsigned char *sqlitefts_sqlite3_value_text(sqlite3_value *val) {
    return sqlite3_api->value_text(val);
}

SQLITEFTS_EXPORT int sqlitefts_sqlite3_value_int(sqlite3_value *val) {
    return sqlite3_api->value_int(val);
}

SQLITEFTS_EXPORT int sqlitefts_sqlite3_prepare_v2(
    sqlite3 *db,
    const char *sql,
    int nByte,
    sqlite3_stmt **ppStmt,
    const char **pzTail
) {
    return sqlite3_api->prepare_v2(db, sql, nByte, ppStmt, pzTail);
}

SQLITEFTS_EXPORT int sqlitefts_sqlite3_prepare(
    sqlite3 *db,
    const char *sql,
    int nByte,
    sqlite3_stmt **ppStmt,
    const char **pzTail
) {
    return sqlite3_api->prepare(db, sql, nByte, ppStmt, pzTail);
}

SQLITEFTS_EXPORT int sqlitefts_sqlite3_bind_pointer(
    sqlite3_stmt *stmt,
    int idx,
    void *ptr,
    const char *type,
    void (*dtor)(void *)
) {
    return sqlite3_api->bind_pointer(stmt, idx, ptr, type, dtor);
}

SQLITEFTS_EXPORT int sqlitefts_sqlite3_step(sqlite3_stmt *stmt) {
    return sqlite3_api->step(stmt);
}

SQLITEFTS_EXPORT int sqlitefts_sqlite3_finalize(sqlite3_stmt *stmt) {
    return sqlite3_api->finalize(stmt);
}

SQLITEFTS_EXPORT int sqlitefts_sqlite3_errcode(sqlite3 *db) {
    return sqlite3_api->errcode(db);
}

SQLITEFTS_EXPORT int sqlitefts_sqlite3_extended_errcode(sqlite3 *db) {
    return sqlite3_api->extended_errcode(db);
}

SQLITEFTS_EXPORT const char *sqlitefts_sqlite3_errmsg(sqlite3 *db) {
    return sqlite3_api->errmsg(db);
}

SQLITEFTS_EXPORT const void *sqlitefts_sqlite3_errmsg16(sqlite3 *db) {
    return sqlite3_api->errmsg16(db);
}

SQLITEFTS_EXPORT const char *sqlitefts_sqlite3_errstr(int rc) {
    return sqlite3_api->errstr(rc);
}
