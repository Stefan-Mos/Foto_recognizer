# 🐾 AI Image Sorter - Animal Classification

A web application that uses a trained CNN to automatically classify and sort your photos into **cats**, **dogs**, and **horses** categories. Upload your images and download them organized by AI predictions!

## Features

✨ **Drag & Drop Upload** - Easy file selection  
🤖 **AI-Powered Classification** - Uses TensorFlow CNN trained on animal photos  
📦 **Batch Processing** - Upload multiple images at once  
⬇️ **Organized Download** - Get sorted images in a ZIP file with folder structure  
🎨 **Beautiful UI** - Modern, responsive web interface  
⚡ **Fast Processing** - Real-time image classification  

## Project Structure

```
My_Own_Foto_recognizer/
├── main.py                  # FastAPI backend
├── sorter.py               # Image sorting & CNN prediction
├── cnn_animal_sorter.py    # Model training script (reference)
├── animal_model.keras      # Pre-trained CNN model
├── static/
│   ├── index.html          # Homepage (UI)
│   ├── css/
│   │   └── style.css       # Styling
│   └── js/
│       └── app.js          # Frontend logic
├── uploads/                # Temporary upload directory
├── output/                 # Sorted images output
└── requirements.txt        # Python dependencies
```

## Installation

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Verify Model File

Make sure `animal_model.keras` exists in the project root. This is your trained CNN model.

## Usage

### Start the Server

```bash
uvicorn main:app --reload
```

The server will start at `http://localhost:8000`

### Access the Homepage

Open your browser and visit:  
**http://localhost:8000**

### How to Use

1. **Upload Images** - Drag & drop or click to select image files
2. **Process** - Click "Upload & Sort" button
3. **Wait** - The AI classifier processes your images
4. **Download** - Click "Download Sorted Images" to get ZIP file

Your images will be organized into folders:
```
sorted_images.zip
├── cat/
│   ├── photo1.jpg
│   └── photo2.jpg
├── dog/
│   ├── photo3.jpg
│   └── photo4.jpg
└── horse/
    └── photo5.jpg
```

## API Endpoints

### Upload Endpoint
**POST** `/api/upload`

Upload multiple images for classification.

**Request:**
```
Content-Type: multipart/form-data
Body: files (multiple image files)
```

**Response:**
```json
{
  "output_folder": "output"
}
```

### Download Endpoint
**GET** `/api/download`

Download all sorted images as a ZIP file.

**Response:**
- Content-Type: `application/zip`
- Filename: `sorted_images.zip`

## Model Information

- **Architecture**: Convolutional Neural Network (CNN)
- **Input Size**: 64x64 pixels
- **Categories**: Cat, Dog, Horse
- **Framework**: TensorFlow/Keras
- **Training**: See `cnn_animal_sorter.py` for details

## Configuration

The following directories are auto-created:
- `uploads/` - Temporary storage for uploaded images
- `output/` - Classified and sorted images

To modify class names, edit [sorter.py](sorter.py):

```python
class_names = ["cat", "dog", "horse"]  # Modify these
```

## Troubleshooting

**Problem**: "animal_model.keras not found"  
→ Make sure the trained model file is in the project root directory

**Problem**: CORS errors in browser  
→ CORS is already configured in `main.py` to allow all origins

**Problem**: Images not processing  
→ Ensure images are in standard formats (JPG, PNG, etc.)

## Performance Tips

- **Image Quality**: Use clear, well-lit photos for better classification
- **File Size**: Larger images will take slightly longer to process
- **Batch Size**: Upload 5-20 images at a time for optimal performance

## Development

To modify the CNN model or retrain:

```bash
python cnn_animal_sorter.py
```

This will:
1. Load your training data from `data/animals/` folder
2. Train a new model
3. Save it as `animal_model.keras`

## Next Steps

- Add user authentication
- Implement image preview before classification
- Add confidence scores for predictions
- Create statistics dashboard
- Deploy to cloud (Heroku, AWS, etc.)

## License

Personal use for educational purposes

## Support

For issues or questions about the model accuracy, adjust the training data or model architecture in `cnn_animal_sorter.py`.
