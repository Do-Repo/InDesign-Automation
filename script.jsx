#targetengine "session"
app.scriptPreferences.userInteractionLevel = UserInteractionLevels.NEVER_INTERACT;

var STORE_DATA = {};

function main(csvPath, folderPath) {
    try {
        // Get paths from arguments passed by VBScript
        var csvPath = arguments[0];
        var folderPath = arguments[1];

        if (!csvPath || !folderPath) {
            $.writeln("ERROR_MARKER: CSV file path and template folder path must be provided as arguments.");
            alert("ERROR: CSV file path and template folder path must be provided as arguments.");
            return;
        }

        $.writeln("INFO: Starting script with CSV: " + csvPath + ", Folder: " + folderPath);

        var csvFile = File(csvPath);
        if (!csvFile.exists) {
            $.writeln("ERROR_MARKER: CSV file not found: " + csvPath);
            alert("ERROR: CSV file not found: " + csvPath);
            return;
        }

        var folder = Folder(folderPath);
        if (!folder.exists) {
            $.writeln("ERROR_MARKER: Folder not found: " + folderPath);
            alert("ERROR: Folder not found: " + folderPath);
            return;
        }

        // Read and parse CSV data
        readCsvData(csvPath);

        var storeCount = 0;
        for (var store in STORE_DATA) {
            storeCount++;
        }

        if (storeCount === 0) {
            $.writeln("ERROR_MARKER: No stores found in CSV!");
            alert("ERROR: No stores found in CSV!");
            return;
        }

        $.writeln("INFO: Found " + storeCount + " stores in CSV data");

        var outputFolder = new Folder("C:/Users/yasin/Desktop/ExportedPDFs");
        if (!outputFolder.exists) outputFolder.create();

        var pdfExportPreset = app.pdfExportPresets.item("[High Quality Print]");

        // Process InDesign files in folder
        var files = folder.getFiles("*.indd");
        $.writeln("INFO: Found " + files.length + " InDesign files to process");

        if (files.length === 0) {
            $.writeln("ERROR_MARKER: No InDesign files (.indd) found in folder: " + folderPath);
            alert("ERROR: No InDesign files (.indd) found in folder: " + folderPath);
            return;
        }

        for (var f = 0; f < files.length; f++) {
            try {
                $.writeln("INFO: Processing file " + (f + 1) + "/" + files.length + ": " + files[f].name);
                var doc = app.open(files[f], false);
                updatePricesWithNewSystem(doc);
                // Generate output PDF path
                var pdfFile = File(outputFolder.fsName + "/" + doc.name.replace(/\.indd$/, ".pdf"));
                // Export to PDF
                doc.exportFile(ExportFormat.PDF_TYPE, pdfFile, false, pdfExportPreset);
                $.writeln("INFO: Exported PDF: " + pdfFile.name);
                doc.close(SaveOptions.NO); // Close without saving to preserve template
            } catch (e) {
                $.writeln("ERROR: Error with " + files[f].name + ": " + e.toString());
                alert("Error with " + files[f].name + ": " + e.toString());
            }
        }

        while (app.documents.length > 0) {
            app.documents[0].close(SaveOptions.NO);
        }

        $.writeln("DONE: Processed " + files.length + " files with " + storeCount + " stores.");
        $.writeln("SUCCESS_MARKER: Script completed successfully");

        app.quit();

    } catch (e) {
        $.writeln("ERROR_MARKER: FATAL ERROR: " + e.toString());
        alert("FATAL ERROR: " + e.toString());
        app.quit();
    }
}

function readCsvData(csvPath) {
    try {
        var csvFile = File(csvPath);
        csvFile.encoding = "UTF-8";
        csvFile.open('r');
        var content = csvFile.read();
        csvFile.close();

        var lines = content.split(/\r\n|\r|\n/);
        
        // Convert CSV lines to data array structure
        var data = [];
        for (var i = 0; i < lines.length; i++) {
            if (!lines[i] || lines[i].length === 0) continue;
            
            // Simple CSV parsing - split by comma
            var row = lines[i].split(',');
            
            // Convert to 1-indexed array like Excel
            var excelRow = [null]; // index 0 is null for Excel compatibility
            for (var j = 0; j < row.length; j++) {
                excelRow.push(row[j].replace(/^\s+|\s+$/g, '')); // trim whitespace
            }
            data.push(excelRow);
        }

        // Convert to 1-indexed array like Excel
        var excelData = [null]; // index 0 is null for Excel compatibility
        for (var i = 0; i < data.length; i++) {
            excelData.push(data[i]);
        }

        // Parse the data structure
        parseStoreData(excelData);

    } catch (e) {
        alert("Error reading CSV file: " + e.toString());
        throw e;
    }
}

function parseStoreData(data) {
    if (!data || data.length < 2) {
        alert("ERROR: No data found in CSV file!");
        return;
    }

    // First row contains store headers
    var headerRow = data[1]; // Excel arrays are 1-indexed
    
    var stores = [];
    
    // Parse store headers from first row
    for (var col = 1; col <= headerRow.length; col++) {
        var cellValue = headerRow[col];
        if (cellValue && typeof cellValue === "string") {
            var storeMatch = cellValue.match(/(\d+)\.\s*(.+)/);
            if (storeMatch) {
                var storeId = parseInt(storeMatch[1]);
                var storeName = String(storeMatch[2]).replace(/^\s+|\s+$/g, ''); // Convert to string and trim
                stores.push({
                    id: storeId,
                    name: storeName,
                    startCol: col
                });
            }
        }
    }

    // Determine column ranges for each store (each store has 8 columns)
    for (var i = 0; i < stores.length; i++) {
        stores[i].endCol = stores[i].startCol + 7; // 8 columns per store
    }

    // Initialize store data structure
    for (var s = 0; s < stores.length; s++) {
        STORE_DATA[stores[s].id] = {
            name: stores[s].name,
            products: {}
        };
    }

    // Parse product data starting from row 3
    for (var row = 3; row <= data.length; row++) {
        var rowData = data[row];
        if (!rowData) continue;

        for (var s = 0; s < stores.length; s++) {
            var store = stores[s];
            var storeId = store.id;
            
            // Calculate column positions for this store
            var genericCol = store.startCol;
            var ventilCol = store.startCol + 1;
            var preu1Col = store.startCol + 3;
            var preu2Col = store.startCol + 4;
            var preu3Col = store.startCol + 5;

            // Extract product data
            var generic = rowData[genericCol];
            var ventil = rowData[ventilCol];
            var preu1 = rowData[preu1Col];
            var preu2 = rowData[preu2Col];
            var preu3 = rowData[preu3Col];

            // Skip if no generic code
            if (!generic) continue;

            // Create product key
            var productKey = generic + "." + ventil;

            // Store product data
            STORE_DATA[storeId].products[productKey] = [
                formatPrice(preu1),
                formatPrice(preu2),
                formatPrice(preu3)
            ];
        }
    }
}

function formatPrice(price) {
    if (!price || price === "" || price === "-") {
        return null;
    }
    
    var priceStr = price.toString().replace(/,/g, '.');
    if (/^\d+$/.test(priceStr)) {
        priceStr += ".00";
    }
    
    return priceStr;
}

function updatePricesWithNewSystem(doc) {
    // Find all price tags in format <store.generic.ventil.priceIndex>
    app.findGrepPreferences = NothingEnum.nothing;
    app.findGrepPreferences.findWhat = "<(\\d+)\\.(\\d+)\\.(\\d+)\\.(\\d+)>";

    var found = doc.findGrep();

    for (var f = 0; f < found.length; f++) {
        try {
            var foundText = found[f];
            var fullMatch = foundText.contents;
            
            // Extract components using regex
            var match = fullMatch.match(/<(\d+)\.(\d+)\.(\d+)\.(\d+)>/);
            if (!match) continue;

            var storeId = parseInt(match[1]);
            var generic = match[2];
            var ventil = match[3];
            var priceIndex = parseInt(match[4]) - 1; // Convert to 0-based index

            // Look up the price
            var price = getPriceFromStore(storeId, generic, ventil, priceIndex);
            
            if (price !== null) {
                foundText.contents = price;
            }

        } catch (e) {
            // Skip this occurrence silently
        }
    }

    app.findGrepPreferences = NothingEnum.nothing;
}

function getPriceFromStore(storeId, generic, ventil, priceIndex) {
    // Check if store exists
    if (!STORE_DATA[storeId]) {
        return null;
    }

    var store = STORE_DATA[storeId];
    var productKey = generic + "." + ventil;

    // Check if product exists
    if (!store.products[productKey]) {
        return null;
    }

    var prices = store.products[productKey];

    // Check if price index is valid
    if (priceIndex < 0 || priceIndex >= prices.length) {
        return null;
    }

    return prices[priceIndex];
}

main(arguments[0], arguments[1]);