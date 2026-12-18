/** On phones a .stack table shows each row as a card; label every cell with its column name. */
export const labelStackedTables = () => {
  const label = () => {
    for (const cell of document.querySelectorAll<HTMLTableCellElement>(".stack td:not([data-l])")) {
      const table = cell.closest("table");
      cell.dataset.l = table?.rows[0]?.cells[cell.cellIndex]?.textContent ?? "";
    }
  };
  new MutationObserver(label).observe(document.body, { childList: true, subtree: true });
};
