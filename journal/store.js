"use strict";
// Each save checks the version shown to the user. Two open tabs can append
// independently, but an older view cannot undo an edit or a deletion.
const Notebook = (() => {
  const validate = (current, before) => {
    if (JSON.stringify(current) !== JSON.stringify(before)) {
      throw Error("这条记录刚刚变了，请关掉编辑框，刷新后再试。");
    }
  };
  function memory(initial = []) {
    const rows = new Map(initial.map(row => [row.id, row]));
    return {
      async all() { return [...rows.values()]; },
      async change(after, before) {
        const id = (after ?? before).id;
        validate(rows.get(id), before);
        if (after) rows.set(id, after);
        else rows.delete(id);
      },
      async merge(batch) {
        let added = 0;
        for (const row of batch) {
          if (rows.has(row.id)) continue;
          rows.set(row.id, row);
          added++;
        }
        return added;
      },
    };
  }
  async function open(database = indexedDB) {
    const db = await new Promise((resolve, reject) => {
      const request = database.open("emotisense-journal", 1);
      request.onupgradeneeded = () => request.result.createObjectStore("events", { keyPath: "id" });
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
      request.onblocked = () => reject(Error("请先关闭其他 EmotiSense 窗口。"));
    });
    db.onversionchange = () => db.close();
    function transact(mode, handle) {
      return new Promise((resolve, reject) => {
        const tx = db.transaction("events", mode);
        let result, failure;
        tx.oncomplete = () => resolve(result);
        tx.onabort = () => reject(failure || tx.error || Error("写入失败，请先导出备份。"));
        const store = tx.objectStore("events");
        handle(store, (request, callback) => {
          request.onsuccess = () => {
            try { result = callback(request.result); }
            catch (err) { failure = err; tx.abort(); }
          };
        });
      });
    }
    return {
      all: () => transact("readonly", (store, next) => next(store.getAll(), rows => rows)),
      change: (after, before) => transact("readwrite", (store, next) => {
        const id = (after ?? before).id;
        next(store.get(id), old => {
          validate(old, before);
          if (after) store.put(after);
          else store.delete(id);
        });
      }),
      merge: batch => transact("readwrite", (store, next) => {
        next(store.getAllKeys(), keys => {
          const ids = new Set(keys);
          let added = 0;
          for (const row of batch) {
            if (ids.has(row.id)) continue;
            store.add(row);
            ids.add(row.id);
            added++;
          }
          return added;
        });
      }),
    };
  }
  return { open, memory };
})();
if (typeof module !== "undefined") module.exports = Notebook;
