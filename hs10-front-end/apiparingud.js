// Credit goes to Simon Plenderleith.  https://simonplend.com/how-to-use-fetch-to-post-form-data-as-json-to-your-api/

// Azure App Service API baas-URLid.
const RAAMATUD_API_BASE_URL = "https://ruud-praks12-raamatud.azurewebsites.net";
const OTSING_API_BASE_URL = "https://ruud-praks12-otsing.azurewebsites.net";

function buildApiUrl(baseUrl, path) {
  return baseUrl.replace(/\/$/, "") + path;
}

async function postFormDataAsJson({ url, formData }) {
  const plainFormData = Object.fromEntries(formData.entries());
  const formDataJsonString = JSON.stringify(plainFormData);

  const fetchOptions = {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
    },
    body: formDataJsonString,
  };

  const response = await fetch(url, fetchOptions);

  if (!response.ok) {
    const errorMessage = await response.text();
    throw new Error(errorMessage);
  }

  return response.json();
}

async function getDataAsJson(url) {
  const fetchOptions = {
    method: "GET",
    headers: {
      Accept: "application/json",
    },
  };
  const response = await fetch(url, fetchOptions);

  if (!response.ok) {
    const errorMessage = await response.text();
    throw new Error(errorMessage);
  }
  return response.json();
}

async function deleteObject(url) {
  const fetchOptions = {
    method: "DELETE",
  };
  const response = await fetch(url, fetchOptions);

  if (!response.ok) {
    const errorMessage = await response.text();
    throw new Error(errorMessage);
  }
}

async function downloadBook(bookId) {
  const url = buildApiUrl(RAAMATUD_API_BASE_URL, "/raamatud/" + bookId);
  const response = await fetch(url);

  if (!response.ok) {
    const errorMessage = await response.text();
    throw new Error(errorMessage);
  }

  const blob = await response.blob();
  const downloadUrl = URL.createObjectURL(blob);
  const downloadLink = document.createElement("a");

  downloadLink.href = downloadUrl;
  downloadLink.download = bookId + ".txt";
  document.body.appendChild(downloadLink);
  downloadLink.click();
  downloadLink.remove();
  URL.revokeObjectURL(downloadUrl);
}

async function handleFormSubmit(event) {
  event.preventDefault();

  const form = event.currentTarget;
  const url = form.action;

  try {
    const formData = new FormData(form);
    const responseData = await postFormDataAsJson({ url, formData });

    console.log({ responseData });

    handleResponse(form, responseData);
  } catch (error) {
    console.error(error);
  }
}

async function listiraamatud() {
  const responseData = await getDataAsJson(
    buildApiUrl(RAAMATUD_API_BASE_URL, "/raamatud/"),
  );

  const resultElement = document.getElementById("raamatud_result");
  resultElement.innerHTML = "";

  for (var raamat of responseData.raamatud) {
    const raamatUrl = buildApiUrl(RAAMATUD_API_BASE_URL, "/raamatud/" + raamat);
    const pdfUrl = buildApiUrl(RAAMATUD_API_BASE_URL, "/raamatud/" + raamat + "/pdf");
    resultElement.innerHTML +=
      '<a href="#" onclick="downloadBook(\'' +
      raamat +
      '\'); return false;">' +
      raamat +
      ".txt</a> " +
      '<a href="' +
      pdfUrl +
      '" target="_blank" rel="noopener">[pdf]</a> ' +
      '<a href="#" onclick="deleteObject(\'' +
      raamatUrl +
      "').then(listiraamatud); return false;\"> [kustuta]</a>" +
      "<br />";
  }
}

function handleResponse(form, responseData) {
  const resultElement = document.getElementById("tulemus");

  if (form.id == "frontform") {
    resultElement.innerHTML = responseData.tulemus;
    listiraamatud();
  }

  if (form.id === "otsinguform") {
    var output =
      "Sõne " + responseData.sone + " leiti järgmistest raamatutest: <br/>";

    for (var tulemus of responseData.tulemused) {
      output +=
        "Raamat " +
        tulemus.raamatu_id +
        " - " +
        tulemus.leitud +
        " korda! <br/>";
    }

    resultElement.innerHTML = output;
  }
}
