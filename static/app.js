const dropZone = document.getElementById('drop-zone');
const fileInput = document.getElementById('file-input');
const convertButton = document.getElementById('convert');
const resetButton = document.getElementById('reset');
const statusMessage = document.getElementById('status');
const preview = document.getElementById('preview');
const previewImage = document.getElementById('preview-image');
const controls = document.getElementById('controls');

let selectedFile = null;

function updateStatus(message, isError = false) {
  statusMessage.textContent = message;
  statusMessage.dataset.state = isError ? 'error' : 'ready';
}

function showPreview(file) {
  const reader = new FileReader();
  reader.onload = () => {
    previewImage.src = reader.result;
    preview.hidden = false;
  };
  reader.readAsDataURL(file);
}

function setFile(file) {
  if (!file) {
    selectedFile = null;
    preview.hidden = true;
    updateStatus('Waiting for an image.');
    return;
  }

  selectedFile = file;
  updateStatus(`Selected ${file.name}. Ready to convert.`);
  showPreview(file);
}

['dragenter', 'dragover'].forEach((eventName) => {
  dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropZone.classList.add('dragging');
  });
});

['dragleave', 'drop'].forEach((eventName) => {
  dropZone.addEventListener(eventName, (event) => {
    event.preventDefault();
    dropZone.classList.remove('dragging');
  });
});

dropZone.addEventListener('drop', (event) => {
  const [file] = event.dataTransfer.files;
  if (file) {
    fileInput.files = event.dataTransfer.files;
    setFile(file);
  }
});

dropZone.addEventListener('click', () => {
  fileInput.click();
});

fileInput.addEventListener('change', (event) => {
  const [file] = event.target.files;
  setFile(file);
});

convertButton.addEventListener('click', async () => {
  if (!selectedFile) {
    updateStatus('Please select an image before converting.', true);
    return;
  }

  const formData = new FormData(controls);
  formData.append('image', selectedFile);

  updateStatus('Processing image into STL...');
  convertButton.disabled = true;

  try {
    const response = await fetch('/api/convert', {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) {
      const message = await response.text();
      updateStatus(message || 'Conversion failed.', true);
      convertButton.disabled = false;
      return;
    }

    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'heightmap.stl';
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);

    updateStatus('STL generated! Check your downloads.');
  } catch (error) {
    updateStatus('Network error while converting image.', true);
  } finally {
    convertButton.disabled = false;
  }
});

resetButton.addEventListener('click', () => {
  fileInput.value = '';
  setFile(null);
});
