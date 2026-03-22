/*
Copyright © 2026 KAI CHU CHUNG <cage.chung@gmail.com>
*/
package cmd

import (
	"bytes"
	"crypto/sha1"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"time"

	"github.com/spf13/cobra"
)

const (
	alfredClipboardDBRelativePath = "Library/Application Support/Alfred/Databases/clipboard.alfdb"
	listHistoryLimit              = 50
)

type clipboardRecord struct {
	Item     string
	TS       float64
	App      string
	DataHash string
}

// listHistoryCmd represents the listHistory command
var listHistoryCmd = &cobra.Command{
	Use:   "listHistory",
	Short: "列出 Alfred clipboard 歷史",
	Run: func(cmd *cobra.Command, args []string) {
		renderListHistory(strings.TrimSpace(strings.Join(args, " ")))
	},
}

func renderListHistory(query string) {
	records, err := loadClipboardHistory(query)
	if err != nil {
		wf.NewItem("無法讀取 Alfred clipboard 歷史").
			Subtitle(err.Error()).
			Valid(false)
		wf.SendFeedback()
		return
	}

	if len(records) == 0 {
		wf.NewItem("找不到 clipboard 歷史").
			Subtitle("請確認 Alfred Clipboard History 已啟用，或調整搜尋關鍵字。").
			Valid(false)
		wf.SendFeedback()
		return
	}

	for _, record := range records {
		title := oneLine(record.Item)
		if title == "" {
			title = "(空白內容)"
		}

		subtitleParts := make([]string, 0, 2)
		if record.App != "" {
			subtitleParts = append(subtitleParts, record.App)
		}
		subtitleParts = append(subtitleParts, formatClipboardTime(record.TS))

		item := wf.NewItem(title).
			Subtitle(strings.Join(subtitleParts, " | ")).
			Arg(record.Item).
			Copytext(record.Item).
			Largetype(record.Item).
			Match(strings.Join([]string{record.Item, record.App}, " ")).
			Valid(true)

		if record.DataHash != "" {
			item.UID(record.DataHash)
		}

		if previewPath, err := writeClipboardPreview(record); err == nil {
			item.Quicklook(previewPath)
			item.Shift().
				Subtitle("按 Shift 預覽完整 clipboard 內容").
				Valid(true)
		}
	}

	wf.SendFeedback()
}

func loadClipboardHistory(query string) ([]clipboardRecord, error) {
	dbPath, err := alfredClipboardDBPath()
	if err != nil {
		return nil, err
	}

	if _, err := os.Stat(dbPath); err != nil {
		return nil, fmt.Errorf("找不到 Alfred clipboard database: %s", dbPath)
	}

	sqlQuery := fmt.Sprintf(`
SELECT REPLACE(REPLACE(COALESCE(item, ''), char(10), '\n'), char(13), '\r'),
       ts,
       COALESCE(app, ''),
       COALESCE(dataHash, '')
FROM clipboard
WHERE dataType = 0
`)

	if query != "" {
		sqlQuery += fmt.Sprintf("  AND item LIKE '%%%s%%'\n", escapeSQLiteLiteral(query))
	}
	sqlQuery += fmt.Sprintf("ORDER BY ts DESC\nLIMIT %d;", listHistoryLimit)

	cmd := exec.Command("sqlite3",
		"-noheader",
		"-separator", "\t",
		dbPath,
		sqlQuery,
	)

	var stdout bytes.Buffer
	var stderr bytes.Buffer
	cmd.Stdout = &stdout
	cmd.Stderr = &stderr

	if err := cmd.Run(); err != nil {
		msg := strings.TrimSpace(stderr.String())
		if msg == "" {
			msg = err.Error()
		}
		return nil, fmt.Errorf("查詢 clipboard database 失敗: %s", msg)
	}

	output := strings.TrimRight(stdout.String(), "\n")
	lines := strings.Split(output, "\n")
	records := make([]clipboardRecord, 0, len(lines))
	for _, line := range lines {
		if strings.TrimSpace(line) == "" {
			continue
		}

		parts := strings.SplitN(line, "\t", 4)
		if len(parts) != 4 {
			continue
		}

		ts, err := strconv.ParseFloat(parts[1], 64)
		if err != nil {
			continue
		}

		records = append(records, clipboardRecord{
			Item:     unescapeSQLiteText(parts[0]),
			TS:       ts,
			App:      parts[2],
			DataHash: parts[3],
		})
	}

	return records, nil
}

func alfredClipboardDBPath() (string, error) {
	homeDir, err := os.UserHomeDir()
	if err != nil {
		return "", fmt.Errorf("無法取得家目錄: %w", err)
	}
	return filepath.Join(homeDir, alfredClipboardDBRelativePath), nil
}

func oneLine(text string) string {
	text = strings.ReplaceAll(text, "\r\n", "\n")
	text = strings.ReplaceAll(text, "\r", "\n")
	parts := strings.Fields(text)
	if len(parts) == 0 {
		return ""
	}

	line := strings.Join(parts, " ")
	if len([]rune(line)) > 80 {
		return string([]rune(line)[:80]) + "..."
	}
	return line
}

func formatClipboardTime(ts float64) string {
	base := time.Date(2001, 1, 1, 0, 0, 0, 0, time.UTC)
	seconds := int64(ts)
	nanos := int64((ts - float64(seconds)) * float64(time.Second))
	return base.Add(time.Duration(seconds)*time.Second + time.Duration(nanos)).
		In(time.Local).
		Format("2006-01-02 15:04:05")
}

func unescapeSQLiteText(text string) string {
	text = strings.ReplaceAll(text, `\r`, "\r")
	text = strings.ReplaceAll(text, `\n`, "\n")
	return text
}

func escapeSQLiteLiteral(text string) string {
	return strings.ReplaceAll(text, "'", "''")
}

func writeClipboardPreview(record clipboardRecord) (string, error) {
	previewDir := filepath.Join(wf.CacheDir(), "clipboard-previews")
	if err := os.MkdirAll(previewDir, 0o755); err != nil {
		return "", err
	}

	filename := record.DataHash
	if filename == "" {
		sum := sha1.Sum([]byte(fmt.Sprintf("%s|%f|%s", record.Item, record.TS, record.App)))
		filename = fmt.Sprintf("%x", sum[:])
	}

	previewPath := filepath.Join(previewDir, filename+".txt")
	previewText := buildClipboardPreview(record)
	if err := os.WriteFile(previewPath, []byte(previewText), 0o644); err != nil {
		return "", err
	}

	return previewPath, nil
}

func buildClipboardPreview(record clipboardRecord) string {
	header := []string{
		fmt.Sprintf("來源 App: %s", fallbackText(record.App, "(未知)")),
		fmt.Sprintf("時間: %s", formatClipboardTime(record.TS)),
		"",
		"內容:",
		record.Item,
	}
	return strings.Join(header, "\n")
}

func fallbackText(value, fallback string) string {
	if strings.TrimSpace(value) == "" {
		return fallback
	}
	return value
}

func init() {
	rootCmd.AddCommand(listHistoryCmd)
}
