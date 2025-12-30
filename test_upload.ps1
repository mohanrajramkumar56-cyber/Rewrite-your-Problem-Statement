# Step 1: Create pipeline
$createResponse = Invoke-WebRequest -Uri "http://localhost:8000/api/pipeline/create" -Method POST
$createData = $createResponse.Content | ConvertFrom-Json
$datasetId = $createData.dataset_id
Write-Host "Created pipeline: $datasetId"

# Step 2: Configure LLM
$llmConfig = @{
    provider = "ollama"
    model = "llama2"
} | ConvertTo-Json

$llmResponse = Invoke-WebRequest -Uri "http://localhost:8000/api/pipeline/step1/configure-llm?dataset_id=$datasetId" `
    -Method POST `
    -ContentType "application/json" `
    -Body $llmConfig
Write-Host "LLM configured"

# Step 3: Upload CSV
$filePath = "backend\test_data.csv"
$fileBytes = [System.IO.File]::ReadAllBytes($filePath)
$fileContent = [System.Text.Encoding]::GetEncoding("iso-8859-1").GetString($fileBytes)

$boundary = [System.Guid]::NewGuid().ToString()
$LF = "`r`n"

$bodyLines = (
    "--$boundary",
    "Content-Disposition: form-data; name=`"file`"; filename=`"test_data.csv`"",
    "Content-Type: text/csv$LF",
    $fileContent,
    "--$boundary--$LF"
) -join $LF

try {
    $response = Invoke-WebRequest -Uri "http://localhost:8000/api/pipeline/step2/upload-csv?dataset_id=$datasetId" `
        -Method POST `
        -ContentType "multipart/form-data; boundary=$boundary" `
        -Body $bodyLines
    
    Write-Host "Status: $($response.StatusCode)"
    Write-Host "Response: $($response.Content)"
} catch {
    Write-Host "Error Status: $($_.Exception.Response.StatusCode.value__)"
    $reader = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
    $responseBody = $reader.ReadToEnd()
    Write-Host "Error Response: $responseBody"
}
