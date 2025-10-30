// apps/ai_integration/ai_integration/public/js/lead_client.js
frappe.ui.form.on('Lead', {
    refresh(frm) {
        setTimeout(() => attachKnowMoreButtonHandler(frm), 300);
    }
});

function attachKnowMoreButtonHandler(frm) {
    if (!frm.fields_dict || !frm.fields_dict.custom_know_more) return;
    const $wrapper = $(frm.fields_dict.custom_know_more.wrapper);
    if ($wrapper.length === 0) return;
    const $btn = $wrapper.find('button');
    if ($btn.length === 0) return;
    $btn.off('click.customKnowMore');
    $btn.on('click.customKnowMore', function (e) {
        e.preventDefault();
        handleKnowMoreClick(frm, $btn);
    });
}

function handleKnowMoreClick(frm, $btn) {
    const company = frm.doc.company_name;
    if (!company || company.trim() === "") {
        frappe.throw({
            title: __("Missing Organization Name"),
            message: __("Please enter the Organization Name before clicking 'Know More'.")
        });
        return;
    }

    $btn.prop('disabled', true).text('Fetching...');
    frm.set_value('custom_about_lead_description', __('Fetching organization info...'));
    frm.refresh_field('custom_about_lead_description');

    frappe.call({
        method: 'ai_integration.api.fetch_org_info',
        args: { company_name: company },
        freeze: true,
        freeze_message: __('Getting organization info from AI...'),
        callback: function (r) {
            $btn.prop('disabled', false).text('Know More');

            if (!r || !r.message) {
                frappe.msgprint({
                    title: __('No Response'),
                    message: __('No response from AI server. Please try again later.'),
                    indicator: 'red'
                });
                frm.set_value('custom_about_lead_description', '');
                frm.refresh_field('custom_about_lead_description');
                return;
            }

            const msg = r.message;
            if (msg.success && msg.content) {
                frm.set_value('custom_about_lead_description', msg.content);
                frm.refresh_field('custom_about_lead_description');
                frappe.show_alert({ message: __('Information fetched successfully!'), indicator: 'green' });
                return;
            }

            // If content missing but raw_text present, show that
            if (msg.success && msg.raw_text) {
                const html = `<div><strong>${frappe.utils.escape_html(company)}</strong><p>${frappe.utils.escape_html(msg.raw_text)}</p></div>`;
                frm.set_value('custom_about_lead_description', html);
                frm.refresh_field('custom_about_lead_description');
                frappe.show_alert({ message: __('Information fetched (raw text) — see description'), indicator: 'green' });
                return;
            }

            // Show returned error if present
            if (msg.error) {
                frappe.msgprint({
                    title: __('AI Error'),
                    message: __(msg.error || 'Unable to fetch details.'),
                    indicator: 'red'
                });
            } else {
                frappe.msgprint({
                    title: __('No Data'),
                    message: __('AI returned no usable data. Check server logs (Error Log) for raw response.'),
                    indicator: 'red'
                });
            }
            frm.set_value('custom_about_lead_description', '');
            frm.refresh_field('custom_about_lead_description');
        },
        error: function (err) {
            $btn.prop('disabled', false).text('Know More');
            frappe.msgprint({
                title: __('Request Failed'),
                message: __('Unable to reach AI server. Check your internet connection or logs.'),
                indicator: 'red'
            });
            console.error('Error:', err);
            frm.set_value('custom_about_lead_description', '');
            frm.refresh_field('custom_about_lead_description');
        }
    });
}

