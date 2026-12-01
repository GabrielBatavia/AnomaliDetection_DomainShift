import math


def validate_import(primary, train, validation, test, baseline, validation_scores, conditions, predictions):
    """Reject incomplete or mixed source snapshots before any scientific cache mutation."""
    def unique_ids(rows, label):
        ids=[r['image_id'] for r in rows]
        if len(ids)!=len(set(ids)):
            raise ValueError(f'{label} contains duplicate image IDs; cache was preserved')
        return set(ids)
    primary_ids=unique_ids(primary,'Primary manifest')
    train_ids=unique_ids(train,'Training split')
    validation_ids=unique_ids(validation,'Validation split')
    test_ids=unique_ids(test,'Test split')
    if train_ids&validation_ids or train_ids&test_ids or validation_ids&test_ids:
        raise ValueError('Source split IDs overlap; cache was preserved')
    if train_ids|validation_ids|test_ids!=primary_ids:
        raise ValueError('Source splits do not cover the primary manifest; cache was preserved')
    labels={r['image_id']:r['ground_truth_class'] for r in primary}
    if any(labels[i]!='normal' for i in train_ids|validation_ids):
        raise ValueError('Normal-only training/calibration source protocol was violated; cache was preserved')
    if unique_ids(baseline,'Baseline predictions')!=test_ids or unique_ids(validation_scores,'Calibration scores')!=validation_ids:
        raise ValueError('Prediction/calibration IDs do not match their source splits; cache was preserved')
    condition_ids={r['condition_id'] for r in conditions}
    pairs={(r['condition_id'],r['image_id']) for r in predictions}
    expected={(condition_id,image_id) for condition_id in condition_ids for image_id in test_ids}
    if len(pairs)!=len(predictions) or pairs!=expected:
        raise ValueError('Stress-test image/condition Cartesian coverage is incomplete or duplicated; cache was preserved')
    for rows,keys in ((baseline,('anomaly_score',)),(validation_scores,('anomaly_score',)),(predictions,('original_score','shifted_score','fixed_threshold'))):
        if any(not math.isfinite(float(row[key])) for row in rows for key in keys):
            raise ValueError('Scientific source contains nonfinite scores; cache was preserved')
