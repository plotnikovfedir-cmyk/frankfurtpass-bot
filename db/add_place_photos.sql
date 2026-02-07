-- Migration: Add place_photos table for multiple photos per place
-- Date: 2026-02-06

-- Create place_photos table
CREATE TABLE IF NOT EXISTS place_photos (
    id SERIAL PRIMARY KEY,
    place_id VARCHAR(100) NOT NULL REFERENCES places(id) ON DELETE CASCADE,
    photo_url TEXT NOT NULL,
    sort_order INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create index for faster queries
CREATE INDEX IF NOT EXISTS idx_place_photos_place_id ON place_photos(place_id);
CREATE INDEX IF NOT EXISTS idx_place_photos_sort_order ON place_photos(place_id, sort_order);

-- Migrate existing photo_url from places table to place_photos
INSERT INTO place_photos (place_id, photo_url, sort_order)
SELECT id, photo_url, 0
FROM places
WHERE photo_url IS NOT NULL AND photo_url != '';
