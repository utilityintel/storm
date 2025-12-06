$(function () {
    var auto_email_disabled = false;
    $('#responseModal').on('click', '.auto-email', function (e) {
        e.preventDefault();

        const button = $(this); 
        $('.auto-email').prop('disabled', true).text('Please wait...');

        if (auto_email_disabled) {
            alert('Please wait for the previous email to finish sending.');
            $('.auto-email').prop('disabled', false).text('Email'); 
            return false;
        }

        var c = confirm('Are you sure you wish to send automatically to ' + button.data('name') + '?');
        if (c) {
            auto_email_disabled = true;
            const emailUrl = button.data('url');
            const supplierId = button.data('supplier');
            const coords_e = button.data('ng-eastings');
            const coords_n = button.data('ng-northings');
            const address = button.data('address');
            $.post(emailUrl, { 'supplier': supplierId, 'easting': coords_e, 'northing': coords_n, 'address': address })
                .done(function (data) {
                    auto_email_disabled = false;
                    $('.auto-email').prop('disabled', false).text('Email'); // Reset text

                    if (data.success == true) {
                        button.text('Sent!');
                    }
                    location.reload();
                })
                .fail(function () {
                    auto_email_disabled = false;
                    $('.auto-email').prop('disabled', false).text('Email'); // Reset text
                });
        } else {
            $('.auto-email').prop('disabled', false).text('Email');
        }
    });

    $('#responseModal').on('click', '.change-supplier-status', function (e) {
        e.preventDefault();
        const button = $(this);
        const supplierId = button.data('supplier-id');
        const transition = button.data('transition');

        const updateUrl = button.data('update-url');
        button.closest('.btn-group').find('.btn').addClass('disabled');

        $.post(updateUrl, { 'status': transition })
            .done(function (response) {
                if (response.success) {
                    location.reload();
                } else {
                    button.closest('.btn-group').find('.btn').removeClass('disabled');
                }
            })
            .fail(function () {
                button.closest('.btn-group').find('.btn').removeClass('disabled');
            });
    });




    $('#responseModal').on('click', '.delete_document', function (e) {
        e.preventDefault();
        const button = $(this);
        const reportid = button.data('report-id');
        const deleteURL = button.data('delete-url');

        button.closest('.btn-group').find('.btn').addClass('disabled');

        $.post(deleteURL, { 'reportid': reportid })
            .done(function (response) {
                if (response.success) {
                    location.reload();
                } else {
                    button.closest('.btn-group').find('.btn').removeClass('disabled');
                }
            })
            .fail(function () {
                button.closest('.btn-group').find('.btn').removeClass('disabled');
            });
    });

    $('#responseModal').on('click', '.remove-response-btn', function (e) {
        e.preventDefault();
        const button = $(this);
        const reportid = button.data('report-id');
        const supplierid = button.data('supplier-id');
        const deleteURL = button.data('remove-url');

        button.closest('.btn-group').find('.btn').addClass('disabled');

        $.post(deleteURL)
            .done(function (response) {
                if (response.success) {
                    location.reload();
                } else {
                    button.closest('.btn-group').find('.btn').removeClass('disabled');
                }
            })
            .fail(function () {
                button.closest('.btn-group').find('.btn').removeClass('disabled');
            });
    });

    $('#uploadKmlBtn').on('click', function () {
        const uploadButton = $(this);
        const uploadUrl = uploadButton.data('upload-url');
        const form = $('#kml-upload-form')[0];
        const statusDiv = $('#kml-upload-status');

        const formData = new FormData(form);

        if (!form.kml_file.files[0]) {
            statusDiv.html('<div class="alert alert-warning">Please select a file to upload.</div>');
            return;
        }

        uploadButton.prop('disabled', true).text('Uploading...');
        statusDiv.html('');

        $.ajax({
            url: uploadUrl,
            method: 'POST',
            data: formData,
            processData: false,
            contentType: false,
            success: function (response) {
                if (response.success) {
                    statusDiv.html(`<div class="alert alert-success">${response.message} Page will reload.</div>`);
                    setTimeout(() => location.reload(), 2000);
                } else {
                    statusDiv.html(`<div class="alert alert-danger">${response.message}</div>`);
                    uploadButton.prop('disabled', false).text('Upload and Import');
                }
            },
            error: function () {
                statusDiv.html('<div class="alert alert-danger">An unexpected server error occurred.</div>');
                uploadButton.prop('disabled', false).text('Upload and Import');
            }
        });
    });

    $(document).on('click', '.add-supplier-btn', function () {
        console.log("Add Supplier button clicked.");

        const tableBody = $('#supplier-list-body');
        const templateRow = $('#add-supplier-template tr').clone();
        const suppliersUrl = $(this).data('url');

        $.ajax({
            url: suppliersUrl,
            method: 'GET',

            success: function (suppliers) {
                if (!Array.isArray(suppliers)) {
                    alert("Could not load a valid supplier list.");
                    return;
                }

                const selectDropdown = templateRow.find('.new-supplier-select');

                selectDropdown.empty();
                selectDropdown.append($('<option>', {
                    value: "",
                    text: "--- Please Select ---",
                    disabled: true,
                    selected: true
                }));

                suppliers.sort((a, b) => a.name.localeCompare(b.name));

                $.each(suppliers, function (index, supplier) {
                    selectDropdown.append($('<option>', {
                        value: supplier.id,
                        text: supplier.name
                    }));
                });

                selectDropdown.append($('<option>', {
                    value: "-1",
                    text: "--- Other (New Supplier) ---"
                }));

                tableBody.append(templateRow);
            },
            error: function (xhr, status, error) {
                console.error("Failed to fetch suppliers. Status:", status, "Error:", error);
                alert("Error: Could not fetch the supplier list from the server.");
            }
        });
    });

    $(function () {
        $('#supplier-list-body').on('click', '.save-new-supplier-btn', function (e) {
            e.preventDefault();
            const saveButton = $(this);
            const row = saveButton.closest('tr');

            // 1. Get the survey ID from the data attribute on the table body
            const surveyId = $('#supplier-list-body').data('survey-id');
            if (!surveyId) {
                alert('Error: Could not find survey ID.');
                return;
            }
            const dataToSave = row.find('input, select').serialize();
            console.log(dataToSave)
            const saveUrl = `add_supplier-response/${surveyId}`

            $.post(saveUrl, dataToSave)
                .done(function (response) {
                    if (response.success) {
                        location.reload(); // The easiest way to show the updated table
                    } else {
                        console.log("call was unsucessful")
                    }
                })
                .fail(function () {
                    console.error('Error: Could not connect to the server to save the supplier.');
                });
        });



        $('#responseModal').on('click', '.upload-btn', function () {
            const supplierId = $(this).data('supplier-id');
            $(`#file-input-${supplierId}`).click();
        });

        // Handles the actual file upload after a file is selected
        $('#responseModal').on('change', '.response-file-input', function () {
            const fileInput = $(this);
            const uploadUrl = fileInput.data('upload-url');
            const survey_id = fileInput.data('survey-id');
            const client_id = fileInput.data('client-id')
            const supplier_id = fileInput.data('supplier-id')

            const file = fileInput[0].files[0];
            if (!file) { return; }

            const formData = new FormData();
            formData.append('attachment', file);
            formData.append('survey_id', survey_id)
            formData.append('client_id', client_id)
            formData.append('supplier_id', supplier_id)
            // You can add a loading indicator here

            $.ajax({
                url: uploadUrl,
                method: 'POST',
                data: formData,
                processData: false,
                contentType: false,
                success: function (response) {
                    if (response.success) {
                        location.reload();
                    }
                },
                error: function () {
                    alert('An unexpected error occurred during upload.');
                }
            });
        });

    });

    $('#supplier-list-body').on('change', '.new-supplier-select', function () {

    });

    $('#supplier-list-body').on('click', '.save-new-supplier-btn', function (e) {

    });

});