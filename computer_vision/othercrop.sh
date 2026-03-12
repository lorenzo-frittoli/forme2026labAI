# Create the 'cropped' directory if it doesn't already exist
mkdir -p cropped

# Loop through all mp4 files in the 'output' folder
for file in output/*.mp4; do
	# Extract just the filename without the path
	filename=$(basename "$file")

	echo "Processing: $filename"

	# Run the FFmpeg command
	ffmpeg -i "$file" -vf "crop=650:350" "cropped/$filename" -y
done

echo "All videos cropped successfully!"
